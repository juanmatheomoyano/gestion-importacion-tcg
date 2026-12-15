def _producto(client, nombre="Caja Aura Seeker", tipo="sellado"):
    r = client.post("/productos", json={"nombre": nombre, "tipo": tipo, "idioma": "JP"})
    assert r.status_code == 201
    return r.json()["id"]


def _lote(client, producto_id, cantidad=4, precio="55.00", estado=None):
    r = client.post(
        "/lotes",
        json={
            "proveedor": "Proveedor de prueba",
            "fecha_compra": "2027-01-10",
            "tipo_cambio": "1200",
            "costo_envio_usd": "40",
            "impuestos_ars": "60000",
            "items": [
                {"producto_id": producto_id, "cantidad": cantidad, "precio_unitario_usd": precio}
            ],
        },
    )
    assert r.status_code == 201, r.text
    lote = r.json()
    if estado:
        client.patch(f"/lotes/{lote['id']}/estado", json={"estado": estado})
    return lote


def test_flujo_completo_lote_costos_stock_venta(client):
    pid = _producto(client)
    lote = _lote(client, pid)
    assert lote["estado"] == "pedido"

    costos = client.get(f"/lotes/{lote['id']}/costos", params={"margen": "0.5"}).json()
    item = costos["items"][0]
    # (220 + 40) * 1200 + 60000 = 372000; por unidad 93000; con 50 % de margen 139500
    assert item["costo_total_ars"] == "372000.00"
    assert item["costo_unitario_ars"] == "93000.00"
    assert item["precio_sugerido_ars"] == "139500.00"

    # Mientras no llega, no hay stock para vender
    stock = client.get("/stock").json()[0]
    assert stock["disponible"] == 0
    r = client.post(
        "/ventas",
        json={"producto_id": pid, "fecha": "2027-01-20", "cantidad": 1, "precio_unitario_ars": "140000"},
    )
    assert r.status_code == 409

    client.patch(f"/lotes/{lote['id']}/estado", json={"estado": "recibido"})
    r = client.post(
        "/ventas",
        json={"producto_id": pid, "fecha": "2027-01-20", "cantidad": 3, "precio_unitario_ars": "140000"},
    )
    assert r.status_code == 201

    stock = client.get("/stock").json()[0]
    assert (stock["ingresado"], stock["vendido"], stock["disponible"]) == (4, 3, 1)

    rent = client.get("/rentabilidad").json()
    assert rent["ventas_ars"] == "420000.00"
    assert rent["costo_vendido_ars"] == "279000.00"
    assert rent["ganancia_ars"] == "141000.00"


def test_lote_con_producto_inexistente(client):
    r = client.post(
        "/lotes",
        json={
            "proveedor": "X",
            "fecha_compra": "2027-01-10",
            "tipo_cambio": "1200",
            "items": [{"producto_id": 999, "cantidad": 1, "precio_unitario_usd": "1"}],
        },
    )
    assert r.status_code == 422


def test_buscar_y_dar_de_alta_desde_catalogo(client):
    r = client.get("/catalogo/cartas", params={"nombre": "pikachu"})
    assert r.status_code == 200
    assert r.json()[0]["id_catalogo"] == "sv8-238"

    r = client.post("/productos/desde-catalogo/sv8-238")
    assert r.status_code == 201
    producto = r.json()
    assert producto["nombre"] == "Pikachu ex"
    assert producto["expansion"] == "Surging Sparks"

    # Darla de alta de nuevo no la duplica
    again = client.post("/productos/desde-catalogo/sv8-238").json()
    assert again["id"] == producto["id"]
