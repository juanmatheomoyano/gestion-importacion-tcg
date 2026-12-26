"""Exporta las respuestas de la API con datos de ejemplo a un JSON.

La versión de demostración de la interfaz (VITE_DEMO=1) lee ese JSON en lugar de
llamar al servidor, así se puede abrir en un navegador sin instalar nada.

    python -m app.exportar_demo ../frontend/src/demo/datos.json
"""
import json
import sys
from datetime import date, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from .auth import solo_admin, usuario_actual
from .database import Base, get_db
from .main import app
from .models import Rol, Usuario
from .services import demo
from .services.cotizaciones import HORA_ARGENTINA

RUTAS = [
    "/reportes/resumen",
    "/reportes/ventas-por-mes",
    "/reportes/ventas-por-dia?dias=30",
    "/reportes/rentabilidad-por-producto",
    "/reportes/rentabilidad-por-canal",
    "/reportes/ventas-por-tipo",
    "/reportes/costos-por-lote",
    "/reportes/stock-valorizado",
    "/cotizaciones",
    "/canales",
    "/productos",
    "/lotes",
    "/ventas",
    "/stock",
    "/rentabilidad",
]


def exportar(destino: str, hoy: date | None = None) -> dict:
    hoy = hoy or datetime.now(HORA_ARGENTINA).date()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Sesion = sessionmaker(bind=engine, expire_on_commit=False)
    with Sesion() as db:
        demo.generar(db, hoy=hoy)

    def db_demo():
        with Sesion() as db:
            yield db

    usuario = Usuario(id=1, email="demo@ejemplo.com", nombre="Demo", rol=Rol.admin, activo=True, clave_hash="-")
    app.dependency_overrides[get_db] = db_demo
    app.dependency_overrides[usuario_actual] = lambda: usuario
    app.dependency_overrides[solo_admin] = lambda: usuario
    try:
        # Sin "with": así no corre el arranque de la app, que crearía un administrador.
        cliente = TestClient(app)
        datos = {ruta.split("?")[0]: cliente.get(ruta).json() for ruta in RUTAS}
        for lote in datos["/lotes"]:
            datos[f"/lotes/{lote['id']}/costos"] = cliente.get(
                f"/lotes/{lote['id']}/costos", params={"margen": "0.4", "canal": "web"}
            ).json()
    finally:
        app.dependency_overrides.clear()
    datos["_generado"] = hoy.isoformat()
    with open(destino, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False, separators=(",", ":"))
    return datos


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else "datos-demo.json"
    datos = exportar(destino)
    print(f"Exportado {destino}: {len(datos) - 1} respuestas.")
