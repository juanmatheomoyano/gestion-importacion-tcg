"""Datos del tablero: variación mensual, ventas por día, mix, cobertura de stock y demo."""
from collections import defaultdict
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import EstadoLote, Lote, Venta
from app.services import demo, inventario, reportes

from .test_reportes import _escenario


def _db(client):
    from app.database import get_db
    from app.main import app

    return next(app.dependency_overrides[get_db]())


def test_resumen_compara_con_el_mes_anterior(client):
    _escenario(client)
    datos = reportes.resumen(_db(client), hoy=date(2027, 2, 15))
    # Febrero: 160.000 + 50.000; enero: 150.000.
    assert datos["variacion_ventas"] == Decimal("0.4000")
    # Ganancia: febrero 35.000 (51.000 de la caja y -16.000 de la carta), enero 57.000.
    assert datos["ganancia_mes_ars"] == Decimal("35000.00")
    assert datos["variacion_ganancia"] == Decimal("-0.3860")
    assert datos["operaciones_mes"] == 2
    assert datos["ticket_promedio_ars"] == Decimal("105000.00")
    assert datos["margen_mes"] == Decimal("0.1667")
    assert datos["ventas_12_meses_ars"] == Decimal("360000.00")


def test_resumen_sin_mes_anterior_no_inventa_variacion(client):
    _escenario(client)
    datos = reportes.resumen(_db(client), hoy=date(2027, 1, 20))
    assert datos["variacion_ventas"] is None
    assert datos["ventas_mes_anterior_ars"] == Decimal("0.00")


def test_ventas_por_dia_completa_los_dias_sin_ventas(client):
    _escenario(client)
    r = client.get("/reportes/ventas-por-dia", params={"hasta": "2027-02-05", "dias": 7})
    assert r.status_code == 200, r.text
    dias = r.json()
    assert [d["fecha"] for d in dias][0] == "2027-01-30"
    assert len(dias) == 7
    por_fecha = {d["fecha"]: d for d in dias}
    assert por_fecha["2027-02-03"]["ventas_ars"] == "160000.00"
    assert por_fecha["2027-02-01"]["operaciones"] == 0
    assert client.get("/reportes/ventas-por-dia", params={"dias": 0}).status_code == 422


def test_ventas_por_tipo(client):
    _escenario(client)
    filas = {f["tipo"]: f for f in client.get("/reportes/ventas-por-tipo").json()}
    assert filas["sellado"]["unidades"] == 2
    assert filas["carta"]["ganancia_ars"] == "-16000.00"


def test_cobertura_de_stock(client):
    caja, _ = _escenario(client)
    filas = {f["producto_id"]: f for f in reportes.stock_valorizado(_db(client), hoy=date(2027, 2, 10))}
    # 2 cajas vendidas en 90 días y quedan 2: alcanzan para 90 días a ese ritmo.
    assert filas[caja]["vendidas_90_dias"] == 2
    assert filas[caja]["dias_cobertura"] == 90
    sin_ventas = reportes.stock_valorizado(_db(client), hoy=date(2028, 1, 1))
    assert all(f["dias_cobertura"] is None for f in sin_ventas)


@pytest.fixture()
def base_vacia():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:
        yield db


def test_demo_de_un_anio_es_coherente(base_vacia):
    hoy = date(2026, 12, 20)
    cargado = demo.generar(base_vacia, hoy=hoy)
    assert cargado["ventas"] > 200 and cargado["lotes"] >= 12
    # Nunca se vende más de lo que entró.
    assert min(s["disponible"] for s in inventario.calcular_stock(base_vacia)) >= 0
    # Hay ventas en los 12 meses y ninguna antes de que llegue el primer lote.
    meses = {m["mes"] for m in reportes.ventas_por_mes(base_vacia)}
    assert len(meses) >= 12
    primera_llegada = min(
        lote.fecha_compra for lote in base_vacia.query(Lote).filter(Lote.estado == EstadoLote.recibido)
    )
    assert min(v.fecha for v in base_vacia.query(Venta)) > primera_llegada
    # Queda al menos un lote en camino para el tablero.
    assert reportes.resumen(base_vacia, hoy=hoy)["lotes_en_camino"] >= 1


def test_demo_es_reproducible():
    resultados = []
    for _ in range(2):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        with sessionmaker(bind=engine)() as db:
            demo.generar(db, hoy=date(2026, 12, 20))
            totales = defaultdict(Decimal)
            for v in db.query(Venta):
                totales[v.fecha] += v.precio_unitario_ars * v.cantidad
            resultados.append(dict(totales))
    assert resultados[0] == resultados[1]
