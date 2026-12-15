from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import catalogo, lotes, productos, ventas


@asynccontextmanager
async def lifespan(_: FastAPI):
    # En esta etapa las tablas se crean al iniciar. Las migraciones con Alembic quedan para la próxima.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Gestión de importación y reventa TCG",
    description="Lotes importados, costo real por carta, stock, ventas y rentabilidad.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(productos.router)
app.include_router(catalogo.router)
app.include_router(lotes.router)
app.include_router(ventas.router)


@app.get("/salud", tags=["sistema"])
def salud():
    return {"estado": "ok"}
