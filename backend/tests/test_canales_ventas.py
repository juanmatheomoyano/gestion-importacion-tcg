from .test_api import _lote, _producto


def test_comisiones_por_canal_y_venta_neta(client):
    assert {c["canal"] for c in client.get("/canales").json()} == {"web", "marketplace", "presencial"}
    r = client.put("/canales/marketplace", json={"comision": "0.13", "costo_fijo_ars": "1000"})
    assert r.status_code == 200
    assert client.put("/canales/marketplace", json={"comision": "1.5"}).status_code == 422

    pid = _producto(client)
    _lote(client, pid, estado="recibido")  # costo unitario 93000
    r = client.post(
        "/ventas",
        json={
            "producto_id": pid,
            "fecha": "2027-01-20",
            "cantidad": 2,
            "precio_unitario_ars": "150000",
            "canal": "marketplace",
        },
    )
    assert r.status_code == 201
    venta = r.json()
    # 300000 * 13 % + 1000 de cargo fijo
    assert venta["comision_ars"] == "40000.00"
    assert venta["total_ars"] == "300000.00"
    assert venta["usuario_id"] is not None

    rent = client.get("/rentabilidad").json()
    assert rent["ventas_ars"] == "300000.00"
    assert rent["comisiones_ars"] == "40000.00"
    assert rent["costo_vendido_ars"] == "186000.00"
    assert rent["ganancia_ars"] == "74000.00"


def test_precio_sugerido_con_la_comision_del_canal(client):
    client.put("/canales/marketplace", json={"comision": "0.25", "costo_fijo_ars": "0"})
    pid = _producto(client)
    lote = _lote(client, pid)
    item = client.get(
        f"/lotes/{lote['id']}/costos", params={"margen": "0.5", "canal": "marketplace"}
    ).json()
    assert item["comision_canal"] == "0.2500"
    # 93000 * 1.5 / 0.75
    assert item["items"][0]["precio_sugerido_ars"] == "186000.00"
    # Si se pasa la comisión a mano, tiene prioridad sobre la del canal.
    item = client.get(
        f"/lotes/{lote['id']}/costos",
        params={"margen": "0.5", "canal": "marketplace", "comision_canal": "0"},
    ).json()
    assert item["items"][0]["precio_sugerido_ars"] == "139500.00"


def test_anular_venta_devuelve_el_stock(client):
    pid = _producto(client)
    _lote(client, pid, estado="recibido")
    venta = client.post(
        "/ventas",
        json={"producto_id": pid, "fecha": "2027-01-20", "cantidad": 4, "precio_unitario_ars": "1"},
    ).json()
    assert client.get("/stock").json()[0]["disponible"] == 0

    r = client.patch(f"/ventas/{venta['id']}/anular")
    assert r.status_code == 200 and r.json()["anulada"] is True
    assert client.patch(f"/ventas/{venta['id']}/anular").status_code == 409
    assert client.patch("/ventas/999/anular").status_code == 404

    assert client.get("/stock").json()[0]["disponible"] == 4
    assert client.get("/ventas").json() == []
    assert len(client.get("/ventas", params={"incluir_anuladas": True}).json()) == 1
    assert client.get("/rentabilidad").json()["ventas_ars"] == "0.00"


def test_filtros_de_ventas(client):
    pid = _producto(client)
    _lote(client, pid, cantidad=10, estado="recibido")
    for fecha, canal in [("2027-01-05", "web"), ("2027-02-10", "presencial"), ("2027-02-20", "web")]:
        client.post(
            "/ventas",
            json={"producto_id": pid, "fecha": fecha, "cantidad": 1, "precio_unitario_ars": "100", "canal": canal},
        )
    assert len(client.get("/ventas", params={"desde": "2027-02-01"}).json()) == 2
    assert len(client.get("/ventas", params={"canal": "web"}).json()) == 2
    assert len(client.get("/ventas", params={"hasta": "2027-01-31", "canal": "web"}).json()) == 1
    assert len(client.get("/stock", params={"solo_con_stock": True}).json()) == 1
