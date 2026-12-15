import httpx
import pytest

from app.services.catalogo import ClienteCatalogo, ErrorCatalogo


def _cliente(manejador):
    return ClienteCatalogo(
        httpx.Client(base_url="https://api.test/v2", transport=httpx.MockTransport(manejador))
    )


@pytest.mark.parametrize(
    "nombre, filtro", [("pika", "name:pika*"), ("charizard ex", 'name:"charizard ex"')]
)
def test_arma_el_filtro_de_busqueda(nombre, filtro):
    pedidos = []

    def manejador(request):
        pedidos.append(request)
        return httpx.Response(200, json={"data": []})

    _cliente(manejador).buscar(nombre)
    assert pedidos[0].url.params["q"] == filtro


def test_error_del_catalogo_se_informa():
    cliente = _cliente(lambda r: httpx.Response(503))
    with pytest.raises(ErrorCatalogo):
        cliente.buscar("pikachu")
