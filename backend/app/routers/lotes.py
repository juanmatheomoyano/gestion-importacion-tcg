from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import models, schemas
from ..database import get_db
from ..services.costos import precio_sugerido
from ..services.inventario import costos_de_lote

router = APIRouter(prefix="/lotes", tags=["lotes"])


def _obtener(db: Session, lote_id: int) -> models.Lote:
    lote = db.scalar(
        select(models.Lote)
        .where(models.Lote.id == lote_id)
        .options(selectinload(models.Lote.items).selectinload(models.ItemLote.producto))
    )
    if not lote:
        raise HTTPException(status_code=404, detail="Lote no encontrado")
    return lote


@router.get("", response_model=list[schemas.Lote])
def listar(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.Lote)
        .options(selectinload(models.Lote.items))
        .order_by(models.Lote.fecha_compra.desc())
    ).all()


@router.post("", response_model=schemas.Lote, status_code=201)
def crear(datos: schemas.LoteCrear, db: Session = Depends(get_db)):
    ids = {i.producto_id for i in datos.items}
    encontrados = set(db.scalars(select(models.Producto.id).where(models.Producto.id.in_(ids))))
    faltantes = sorted(ids - encontrados)
    if faltantes:
        raise HTTPException(status_code=422, detail=f"No existen los productos {faltantes}")

    lote = models.Lote(**datos.model_dump(exclude={"items"}))
    lote.items = [models.ItemLote(**i.model_dump()) for i in datos.items]
    db.add(lote)
    db.commit()
    return _obtener(db, lote.id)


@router.get("/{lote_id}", response_model=schemas.Lote)
def detalle(lote_id: int, db: Session = Depends(get_db)):
    return _obtener(db, lote_id)


@router.patch("/{lote_id}/estado", response_model=schemas.Lote)
def cambiar_estado(lote_id: int, datos: schemas.CambioEstado, db: Session = Depends(get_db)):
    lote = _obtener(db, lote_id)
    lote.estado = datos.estado
    db.commit()
    return _obtener(db, lote_id)


@router.get("/{lote_id}/costos", response_model=schemas.CostosLote)
def costos(
    lote_id: int,
    margen: Decimal = Query(default=Decimal("0.40"), ge=0),
    comision_canal: Decimal = Query(default=Decimal("0"), ge=0, lt=1),
    db: Session = Depends(get_db),
):
    lote = _obtener(db, lote_id)
    nombres = {i.producto_id: i.producto.nombre for i in lote.items}
    items = [
        schemas.CostoItem(
            producto=nombres[c.producto_id],
            precio_sugerido_ars=precio_sugerido(c.costo_unitario_ars, margen, comision_canal),
            **c.__dict__,
        )
        for c in costos_de_lote(lote)
    ]
    return schemas.CostosLote(
        lote_id=lote.id,
        margen=margen,
        comision_canal=comision_canal,
        costo_total_ars=sum((i.costo_total_ars for i in items), Decimal("0")),
        items=items,
    )
