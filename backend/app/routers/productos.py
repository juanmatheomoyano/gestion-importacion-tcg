from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.catalogo import ClienteCatalogo, ErrorCatalogo, get_cliente_catalogo

router = APIRouter(prefix="/productos", tags=["productos"])


@router.get("", response_model=list[schemas.Producto])
def listar(db: Session = Depends(get_db)):
    return db.scalars(select(models.Producto).order_by(models.Producto.nombre)).all()


@router.post("", response_model=schemas.Producto, status_code=201)
def crear(datos: schemas.ProductoCrear, db: Session = Depends(get_db)):
    producto = models.Producto(**datos.model_dump())
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto


@router.post("/desde-catalogo/{id_catalogo}", response_model=schemas.Producto, status_code=201)
def crear_desde_catalogo(
    id_catalogo: str,
    idioma: str = "EN",
    db: Session = Depends(get_db),
    catalogo: ClienteCatalogo = Depends(get_cliente_catalogo),
):
    existente = db.scalar(
        select(models.Producto).where(models.Producto.id_catalogo == id_catalogo)
    )
    if existente:
        return existente
    try:
        carta = catalogo.obtener(id_catalogo)
    except ErrorCatalogo as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    producto = models.Producto(
        nombre=carta.nombre,
        tipo=models.TipoProducto.carta,
        idioma=idioma,
        expansion=carta.expansion,
        id_catalogo=carta.id_catalogo,
        imagen_url=carta.imagen_url,
    )
    db.add(producto)
    db.commit()
    db.refresh(producto)
    return producto
