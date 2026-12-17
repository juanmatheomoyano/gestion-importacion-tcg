import os

# Menos iteraciones de PBKDF2 para que las pruebas corran rápido. Tiene que ir antes de importar la app.
os.environ.setdefault("ITERACIONES_CLAVE", "1000")
os.environ.setdefault("CREAR_TABLAS", "1")

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Rol  # noqa: E402
from app.services.catalogo import ClienteCatalogo, get_cliente_catalogo  # noqa: E402
from app.services.cotizaciones import ClienteDolar, get_cliente_dolar  # noqa: E402
from app.services.usuarios import crear_usuario  # noqa: E402

ADMIN = {"email": "admin@prueba.com", "clave": "clave-segura-1"}
VENDEDOR = {"email": "vendedor@prueba.com", "clave": "clave-segura-2"}

DOLARES = [
    {"moneda": "USD", "casa": "oficial", "nombre": "Oficial", "compra": 1180, "venta": 1220,
     "fechaActualizacion": "2027-01-15T15:00:00.000Z"},
    {"moneda": "USD", "casa": "blue", "nombre": "Blue", "compra": 1230, "venta": 1250,
     "fechaActualizacion": "2027-01-15T15:00:00.000Z"},
    {"moneda": "USD", "casa": "tarjeta", "nombre": "Tarjeta", "compra": None, "venta": 1586,
     "fechaActualizacion": "2027-01-15T15:00:00.000Z"},
    {"moneda": "USD", "casa": "desconocida", "venta": 10},
]


def _api_dolar(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/dolares"):
        return httpx.Response(200, json=DOLARES)
    return httpx.Response(404)

CARTA = {
    "id": "sv8-238",
    "name": "Pikachu ex",
    "number": "238",
    "set": {"name": "Surging Sparks"},
    "images": {"small": "https://images.pokemontcg.io/sv8/238.png"},
}


def _api_falsa(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("/cards"):
        return httpx.Response(200, json={"data": [CARTA]})
    if request.url.path.endswith("/cards/sv8-238"):
        return httpx.Response(200, json={"data": CARTA})
    return httpx.Response(404, json={"error": "not found"})


@pytest.fixture()
def anonimo():
    """Cliente sin sesión iniciada. Crea un administrador y un vendedor en la base."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Sesion = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def db_de_prueba():
        db = Sesion()
        try:
            yield db
        finally:
            db.close()

    catalogo = ClienteCatalogo(
        httpx.Client(base_url="https://api.test/v2", transport=httpx.MockTransport(_api_falsa))
    )
    dolar = ClienteDolar(
        httpx.Client(base_url="https://dolar.test/v1", transport=httpx.MockTransport(_api_dolar))
    )
    with Sesion() as db:
        crear_usuario(db, ADMIN["email"], "Admin", ADMIN["clave"], Rol.admin)
        crear_usuario(db, VENDEDOR["email"], "Vendedor", VENDEDOR["clave"], Rol.vendedor)

    app.dependency_overrides[get_db] = db_de_prueba
    app.dependency_overrides[get_cliente_catalogo] = lambda: catalogo
    app.dependency_overrides[get_cliente_dolar] = lambda: dolar
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def iniciar_sesion(cliente: TestClient, credenciales: dict) -> dict:
    r = cliente.post("/auth/login", json=credenciales)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def client(anonimo):
    """Cliente con sesión de administrador (el caso de la mayoría de las pruebas)."""
    anonimo.headers.update(iniciar_sesion(anonimo, ADMIN))
    return anonimo
