from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import solo_admin
from ..database import get_db
from ..services.catalogo import ClienteCatalogo, ErrorCatalogo, get_cliente_catalogo

router = APIRouter(prefix="/productos", tags=["productos"])


@router.get("", response_model=list[schemas.Producto])
def listar(
    buscar: str | None = None,
    tipo: models.TipoProducto | None = None,
    db: Session = Depends(get_db),
):
    consulta = select(models.Producto).order_by(models.Producto.nombre)
    if buscar:
        consulta = consulta.where(func.lower(models.Producto.nombre).contains(buscar.lower()))
    if tipo:
        consulta = consulta.where(models.Producto.tipo == tipo)
    return db.scalars(consulta).all()


def _obtener(db: Session, producto_id: int) -> models.Producto:
    producto = db.get(models.Producto, producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.get("/{producto_id}", response_model=schemas.Producto)
def detalle(producto_id: int, db: Session = Depends(get_db)):
    return _obtener(db, producto_id)


@router.patch("/{producto_id}", response_model=schemas.Producto)
def modificar(producto_id: int, datos: schemas.ProductoModificar, db: Session = Depends(get_db)):
    producto = _obtener(db, producto_id)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto


@router.delete("/{producto_id}", status_code=204, dependencies=[Depends(solo_admin)])
def borrar(producto_id: int, db: Session = Depends(get_db)):
    """Solo se puede borrar un producto que nunca se compró ni se vendió."""
    producto = _obtener(db, producto_id)
    usado = db.scalar(
        select(func.count()).select_from(models.ItemLote).where(models.ItemLote.producto_id == producto_id)
    ) or db.scalar(
        select(func.count()).select_from(models.Venta).where(models.Venta.producto_id == producto_id)
    )
    if usado:
        raise HTTPException(
            status_code=409, detail="El producto tiene compras o ventas registradas y no se puede borrar"
        )
    db.delete(producto)
    db.commit()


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
