import httpx
import pytest

from app.services.cotizaciones import ClienteDolar, ErrorCotizacion


def test_traer_cotizaciones_de_la_api(client):
    r = client.post("/cotizaciones/actualizar")
    assert r.status_code == 200, r.text
    tipos = {c["tipo"] for c in r.json()}
    # La casa "desconocida" se descarta.
    assert tipos == {"oficial", "blue", "tarjeta"}
    # Repetir el mismo día actualiza en lugar de duplicar.
    client.post("/cotizaciones/actualizar")
    assert len(client.get("/cotizaciones").json()) == 3

    blue = client.get("/cotizaciones/ultima", params={"tipo": "blue"}).json()
    assert blue["venta"] == "1250.0000" and blue["fuente"] == "dolarapi"
    assert blue["fecha"] == "2027-01-15"


def test_carga_manual_y_ultima(client):
    assert client.get("/cotizaciones/ultima").status_code == 404
    client.post("/cotizaciones", json={"fecha": "2027-01-02", "tipo": "oficial", "venta": "1200"})
    client.post("/cotizaciones", json={"fecha": "2027-01-09", "tipo": "oficial", "venta": "1210"})
    client.post("/cotizaciones", json={"fecha": "2027-01-05", "tipo": "tarjeta", "venta": "1570"})
    assert client.get("/cotizaciones/ultima").json()["venta"] == "1210.0000"
    assert client.get("/cotizaciones/ultima", params={"tipo": "tarjeta"}).json()["venta"] == "1570.0000"
    assert len(client.get("/cotizaciones", params={"tipo": "oficial", "desde": "2027-01-03"}).json()) == 1
    assert client.post("/cotizaciones", json={"fecha": "2027-01-02", "tipo": "x", "venta": "0"}).status_code == 422


def _cliente(respuesta) -> ClienteDolar:
    return ClienteDolar(httpx.Client(base_url="https://x.test", transport=httpx.MockTransport(respuesta)))


@pytest.mark.parametrize(
    "respuesta",
    [
        lambda req: httpx.Response(500),
        lambda req: httpx.Response(200, json={"no": "es una lista"}),
        lambda req: httpx.Response(200, json=[{"casa": "oficial", "venta": "abc"}]),
        lambda req: httpx.Response(200, content=b"<html>"),
    ],
)
def test_errores_de_la_api_de_cotizaciones(respuesta):
    with pytest.raises(ErrorCotizacion):
        _cliente(respuesta).obtener()


def test_api_caida_devuelve_502(client):
    from app.main import app
    from app.services.cotizaciones import get_cliente_dolar

    app.dependency_overrides[get_cliente_dolar] = lambda: _cliente(lambda req: httpx.Response(503))
    assert client.post("/cotizaciones/actualizar").status_code == 502
