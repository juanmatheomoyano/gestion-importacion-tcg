from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .auth import usuario_actual
from .config import CORS_ORIGINS, CREAR_TABLAS
from .database import Base, SessionLocal, engine
from .routers import (
    auth,
    canales,
    catalogo,
    cotizaciones,
    lotes,
    productos,
    reportes,
    simulador,
    ventas,
)
from .services.usuarios import crear_admin_inicial


@asynccontextmanager
async def lifespan(_: FastAPI):
    # En desarrollo las tablas se crean al iniciar. En producción se usa Alembic
    # (CREAR_TABLAS=0 y "alembic upgrade head" antes de levantar la API).
    if CREAR_TABLAS:
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        crear_admin_inicial(db)
    yield


app = FastAPI(
    title="Gestión de importación y reventa TCG",
    description="Lotes importados, costo real por carta, stock, ventas y rentabilidad.",
    version="0.3.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

# El login es público; todo lo demás exige un usuario con sesión iniciada.
app.include_router(auth.router)
protegido = [Depends(usuario_actual)]
for modulo in (productos, catalogo, lotes, ventas, canales, cotizaciones, reportes, simulador):
    app.include_router(modulo.router, dependencies=protegido)


@app.get("/salud", tags=["sistema"])
def salud():
    return {"estado": "ok", "version": app.version}
