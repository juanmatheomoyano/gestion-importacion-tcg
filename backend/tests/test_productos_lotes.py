from .test_api import _lote, _producto


def test_editar_buscar_y_borrar_productos(client):
    pid = _producto(client, "Caja Aura Seeker")
    otro = _producto(client, "Pikachu ex", "carta")

    r = client.patch(f"/productos/{pid}", json={"stock_minimo": 3, "expansion": "SV8a"})
    assert r.json()["stock_minimo"] == 3 and r.json()["expansion"] == "SV8a"
    assert client.get(f"/productos/{pid}").json()["nombre"] == "Caja Aura Seeker"
    assert client.get("/productos/999").status_code == 404

    assert [p["id"] for p in client.get("/productos", params={"buscar": "pika"}).json()] == [otro]
    assert [p["id"] for p in client.get("/productos", params={"tipo": "sellado"}).json()] == [pid]

    _lote(client, pid)
    assert client.delete(f"/productos/{pid}").status_code == 409
    assert client.delete(f"/productos/{otro}").status_code == 204
    assert client.get(f"/productos/{otro}").status_code == 404


def test_estados_del_lote(client):
    pid = _producto(client)
    lote = _lote(client, pid)
    assert client.patch(f"/lotes/{lote['id']}/estado", json={"estado": "en_transito"}).status_code == 200
    assert len(client.get("/lotes", params={"estado": "en_transito"}).json()) == 1
    assert client.patch(f"/lotes/{lote['id']}/estado", json={"estado": "recibido"}).status_code == 200
    # Un lote recibido no vuelve atrás ni se borra.
    assert client.patch(f"/lotes/{lote['id']}/estado", json={"estado": "pedido"}).status_code == 409
    assert client.delete(f"/lotes/{lote['id']}").status_code == 409


def test_borrar_lote_no_recibido(client):
    pid = _producto(client)
    lote = _lote(client, pid)
    assert client.delete(f"/lotes/{lote['id']}").status_code == 204
    assert client.get(f"/lotes/{lote['id']}").status_code == 404
    # Ahora el producto ya no tiene compras y se puede borrar.
    assert client.delete(f"/productos/{pid}").status_code == 204
