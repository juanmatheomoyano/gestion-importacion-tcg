import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services.catalogo import ClienteCatalogo, get_cliente_catalogo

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
def client():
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
    app.dependency_overrides[get_db] = db_de_prueba
    app.dependency_overrides[get_cliente_catalogo] = lambda: catalogo
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
