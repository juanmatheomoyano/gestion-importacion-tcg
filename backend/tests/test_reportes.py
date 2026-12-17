from datetime import date

from app.services import reportes

from .test_api import _lote, _producto


def _venta(client, pid, fecha, cantidad, precio, canal="web"):
    r = client.post(
        "/ventas",
        json={"producto_id": pid, "fecha": fecha, "cantidad": cantidad, "precio_unitario_ars": precio, "canal": canal},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _escenario(client):
    """Dos productos con stock recibido y ventas en dos meses."""
    client.put("/canales/marketplace", json={"comision": "0.10", "costo_fijo_ars": "0"})
    caja = _producto(client, "Caja Aura Seeker")
    carta = _producto(client, "Pikachu ex", "carta")
    _lote(client, caja, cantidad=4, estado="recibido")  # costo unitario 93000
    _lote(client, carta, cantidad=2, precio="10", estado="recibido")
    client.patch(f"/productos/{caja}", json={"stock_minimo": 2})
    _venta(client, caja, "2027-01-10", 1, "150000")
    _venta(client, caja, "2027-02-03", 1, "160000", canal="marketplace")
    _venta(client, carta, "2027-02-04", 1, "50000")
    return caja, carta


def test_ventas_por_mes(client):
    _escenario(client)
    meses = client.get("/reportes/ventas-por-mes").json()
    assert [m["mes"] for m in meses] == ["2027-01", "2027-02"]
    enero = meses[0]
    assert enero["unidades"] == 1
    assert enero["ventas_ars"] == "150000.00"
    assert enero["ganancia_ars"] == "57000.00"
    febrero = meses[1]
    assert febrero["comisiones_ars"] == "16000.00"
    solo_febrero = client.get("/reportes/ventas-por-mes", params={"desde": "2027-02-01"}).json()
    assert [m["mes"] for m in solo_febrero] == ["2027-02"]


def test_los_reportes_cierran_con_la_rentabilidad(client):
    _escenario(client)
    meses = client.get("/reportes/ventas-por-mes").json()
    productos = client.get("/reportes/rentabilidad-por-producto").json()
    total = client.get("/rentabilidad").json()
    suma_meses = sum(float(m["ganancia_ars"]) for m in meses)
    suma_productos = sum(float(p["ganancia_ars"]) for p in productos)
    assert round(suma_meses, 2) == round(suma_productos, 2) == float(total["ganancia_ars"])
    # Ordenado por ganancia, de mayor a menor.
    assert productos[0]["producto"] == "Caja Aura Seeker"


def test_stock_valorizado_y_reposicion(client):
    caja, _ = _escenario(client)
    filas = {f["producto_id"]: f for f in client.get("/reportes/stock-valorizado").json()}
    assert filas[caja]["disponible"] == 2
    assert filas[caja]["valor_ars"] == "186000.00"
    assert filas[caja]["reponer"] is True
    a_reponer = client.get("/reportes/stock-valorizado", params={"solo_reponer": True}).json()
    assert [f["producto_id"] for f in a_reponer] == [caja]


def test_resumen_del_tablero(client):
    caja, _ = _escenario(client)
    pendiente = _lote(client, caja, cantidad=2, precio="50")  # sigue en "pedido"
    assert pendiente["estado"] == "pedido"
    client.post("/cotizaciones", json={"fecha": "2027-02-01", "tipo": "oficial", "venta": "1210"})
    r = client.get("/reportes/resumen")
    assert r.status_code == 200
    datos = r.json()
    assert datos["lotes_en_camino"] == 1
    assert datos["usd_en_camino"] == "140.00"  # 2 x 50 + 40 de envío
    assert datos["productos_a_reponer"] == 1
    assert datos["ultima_cotizacion"]["venta"] == "1210.0000"


def test_resumen_de_un_mes_puntual(client):
    _escenario(client)
    # Se llama al servicio con una fecha fija para no depender del día en que corren las pruebas.
    from app.main import app
    from app.database import get_db

    db = next(app.dependency_overrides[get_db]())
    datos = reportes.resumen(db, hoy=date(2027, 2, 15))
    assert datos["mes"] == "2027-02"
    assert datos["unidades_mes"] == 2
    assert str(datos["ventas_mes_ars"]) == "210000.00"


def test_exportar_ventas_csv(client):
    caja, _ = _escenario(client)
    venta = client.get("/ventas").json()[0]
    client.patch(f"/ventas/{venta['id']}/anular")
    r = client.get("/reportes/ventas.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    lineas = r.content.decode("utf-8-sig").strip().splitlines()
    assert lineas[0].startswith("id;fecha;producto")
    assert len(lineas) == 4
    assert any(linea.endswith(";sí") for linea in lineas[1:])
    assert "150000,00" in r.text
