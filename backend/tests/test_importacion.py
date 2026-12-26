"""Costo puesto de una importación: desglose de lotes, simulador y reportes por canal y lote."""
import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from app.services.cotizaciones import ClienteDolar, _fecha
from app.services.costos import GastosLote, ItemCompra, desglosar, precio_sugerido

from .test_api import _lote, _producto
from .test_reportes import _escenario

DATOS = Path(__file__).parent / "datos"


# --- Funciones puras ---


def test_desglose_del_lote():
    d = desglosar(
        [ItemCompra(1, 4, Decimal("55"))],
        GastosLote(Decimal("1200"), Decimal("40"), Decimal("60000"), Decimal("0")),
    )
    assert d.compra_ars == Decimal("264000.00")
    assert d.envio_ars == Decimal("48000.00")
    assert d.impuestos_ars == Decimal("60000.00")
    assert d.total_ars == Decimal("372000.00")
    assert d.costo_promedio_unidad_ars == Decimal("93000.00")
    # (372000 - 264000) / 264000
    assert d.recargo_importacion == Decimal("0.4091")


def test_desglose_de_un_lote_gratis_no_divide_por_cero():
    d = desglosar([ItemCompra(1, 2, Decimal("0"))], GastosLote(Decimal("1200"), Decimal("10")))
    assert d.recargo_importacion == Decimal("0")
    assert d.costo_promedio_unidad_ars == Decimal("6000.00")


def test_precio_sugerido_con_costo_fijo_del_canal():
    # (93000 * 1.4 + 1000) / 0.88
    assert precio_sugerido(Decimal("93000"), Decimal("0.4"), Decimal("0.12"), Decimal("1000")) == Decimal(
        "149090.91"
    )
    with pytest.raises(ValueError):
        precio_sugerido(Decimal("1"), Decimal("0"), Decimal("0"), Decimal("-1"))


# --- Cotizaciones con la respuesta real de dolarapi.com ---


def test_formato_real_de_dolarapi():
    datos = json.loads((DATOS / "dolarapi_2026-12-24.json").read_text())
    cliente = ClienteDolar(
        httpx.Client(
            base_url="https://dolarapi.com/v1",
            transport=httpx.MockTransport(lambda r: httpx.Response(200, json=datos)),
        )
    )
    por_tipo = {c.tipo: c for c in cliente.obtener()}
    assert set(por_tipo) == {"oficial", "blue"}
    assert por_tipo["oficial"].venta == Decimal("1655")
    assert por_tipo["blue"].compra == Decimal("1685")
    assert {c.fecha.isoformat() for c in por_tipo.values()} == {"2026-12-24"}


@pytest.mark.parametrize(
    "valor, esperado",
    [
        ("2026-12-24T23:25:00.000Z", "2026-12-24"),  # 20:25 en Buenos Aires
        ("2026-12-25T01:30:00.000Z", "2026-12-24"),  # 22:30 del 24 en Buenos Aires
        ("2026-12-25T03:00:00.000Z", "2026-12-25"),  # medianoche en Buenos Aires
        ("2026-12-25T10:00:00", "2026-12-25"),  # sin zona: se toma como viene
    ],
)
def test_fecha_de_cotizacion_en_hora_argentina(valor, esperado):
    assert _fecha(valor).isoformat() == esperado


# --- Costos de un lote con desglose ---


def test_costos_del_lote_traen_desglose_y_costo_fijo_del_canal(client):
    client.put("/canales/marketplace", json={"comision": "0.12", "costo_fijo_ars": "1000"})
    lote = _lote(client, _producto(client))
    r = client.get(f"/lotes/{lote['id']}/costos", params={"margen": "0.4", "canal": "marketplace"})
    assert r.status_code == 200, r.text
    datos = r.json()
    assert datos["costo_fijo_canal_ars"] == "1000.00"
    assert datos["items"][0]["precio_sugerido_ars"] == "149090.91"
    assert datos["desglose"]["recargo_importacion"] == "0.4091"
    assert datos["desglose"]["envio_ars"] == "48000.00"


# --- Simulador ---

PEDIDO = {
    "items": [
        {"descripcion": "Caja Aura Seeker", "cantidad": 4, "precio_unitario_usd": "55"},
    ],
    "costo_envio_usd": "40",
    "impuestos_ars": "60000",
    "tipo_cambio": "1200",
    "margen": "0.4",
}


def test_simulador_coincide_con_un_lote_real(client):
    r = client.post("/simulador/importacion", json=PEDIDO)
    assert r.status_code == 200, r.text
    sim = r.json()
    assert sim["origen_tipo_cambio"] == "manual"
    item = sim["items"][0]
    # Mismo número que el lote real de las otras pruebas.
    assert item["costo_unitario_ars"] == "93000.00"
    assert item["precio_equilibrio_ars"] == "93000.00"
    assert item["precio_sugerido_ars"] == "130200.00"
    assert item["ganancia_unitaria_ars"] == "37200.00"
    assert sim["desglose"]["total_ars"] == "372000.00"


def test_simulador_con_impuestos_en_porcentaje_y_canal(client):
    client.put("/canales/marketplace", json={"comision": "0.10", "costo_fijo_ars": "500"})
    pedido = {
        **PEDIDO,
        "items": [
            {"descripcion": "Caja", "cantidad": 2, "precio_unitario_usd": "60"},
            {"descripcion": "Display", "cantidad": 1, "precio_unitario_usd": "80"},
        ],
        "impuestos_ars": "0",
        "impuestos_pct": "0.5",
        "canal": "marketplace",
    }
    sim = client.post("/simulador/importacion", json=pedido).json()
    # (200 + 40) USD * 1200 * 50 %
    assert sim["impuestos_ars"] == "144000.00"
    assert sim["desglose"]["total_ars"] == "432000.00"
    for item in sim["items"]:
        costo = Decimal(item["costo_unitario_ars"])
        equilibrio = Decimal(item["precio_equilibrio_ars"])
        # Vender al precio de equilibrio deja cero después de pagar el canal.
        assert abs(equilibrio * Decimal("0.9") - 500 - costo) < Decimal("0.01")
        assert Decimal(item["ganancia_unitaria_ars"]) == pytest.approx(costo * Decimal("0.4"), abs=0.02)


def test_simulador_usa_la_ultima_cotizacion(client):
    pedido = {k: v for k, v in PEDIDO.items() if k != "tipo_cambio"}
    r = client.post("/simulador/importacion", json=pedido)
    assert r.status_code == 409
    assert "tarjeta" in r.json()["detail"]
    client.post("/cotizaciones/actualizar")  # API simulada: tarjeta 1586 del 15/01/2027
    sim = client.post("/simulador/importacion", json=pedido).json()
    assert sim["tipo_cambio"] == "1586.0000"
    assert sim["origen_tipo_cambio"] == "tarjeta del 2027-01-15"


def test_simulador_valida_los_datos(client):
    assert client.post("/simulador/importacion", json={**PEDIDO, "items": []}).status_code == 422
    malo = {**PEDIDO, "items": [{"descripcion": "x", "cantidad": 0, "precio_unitario_usd": "1"}]}
    assert client.post("/simulador/importacion", json=malo).status_code == 422


def test_el_simulador_pide_sesion(anonimo):
    assert anonimo.post("/simulador/importacion", json=PEDIDO).status_code == 401


# --- Reportes ---


def test_rentabilidad_por_canal(client):
    _escenario(client)
    filas = {f["canal"]: f for f in client.get("/reportes/rentabilidad-por-canal").json()}
    assert set(filas) == {"web", "marketplace", "presencial"}
    assert filas["web"]["ventas"] == 2
    assert filas["marketplace"]["comisiones_ars"] == "16000.00"
    # 160000 - 16000 de comisión - 93000 de costo
    assert filas["marketplace"]["ganancia_ars"] == "51000.00"
    assert filas["presencial"]["ventas_ars"] == "0.00"
    total = client.get("/rentabilidad").json()
    assert sum(Decimal(f["ganancia_ars"]) for f in filas.values()) == Decimal(total["ganancia_ars"])


def test_costos_por_lote_y_recargo_en_el_tablero(client):
    pid = _producto(client)
    _lote(client, pid, estado="recibido")
    _lote(client, pid)  # pedido: no cuenta para el recargo
    filas = client.get("/reportes/costos-por-lote").json()
    assert len(filas) == 2
    assert filas[0]["desglose"]["recargo_importacion"] == "0.4091"
    recibidos = client.get("/reportes/costos-por-lote", params={"estado": "recibido"}).json()
    assert len(recibidos) == 1
    assert client.get("/reportes/resumen").json()["recargo_importacion"] == "0.4091"
