from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.inventario import calcular_rentabilidad, calcular_stock, disponible

router = APIRouter(tags=["ventas y stock"])


@router.get("/ventas", response_model=list[schemas.Venta])
def listar(db: Session = Depends(get_db)):
    return db.scalars(select(models.Venta).order_by(models.Venta.fecha.desc())).all()


@router.post("/ventas", response_model=schemas.Venta, status_code=201)
def registrar(datos: schemas.VentaCrear, db: Session = Depends(get_db)):
    if not db.get(models.Producto, datos.producto_id):
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    hay = disponible(db, datos.producto_id)
    if datos.cantidad > hay:
        raise HTTPException(status_code=409, detail=f"Stock insuficiente: hay {hay}")
    venta = models.Venta(**datos.model_dump())
    db.add(venta)
    db.commit()
    db.refresh(venta)
    return venta


@router.get("/stock", response_model=list[schemas.Stock])
def stock(db: Session = Depends(get_db)):
    return calcular_stock(db)


@router.get("/rentabilidad", response_model=schemas.Rentabilidad)
def rentabilidad(db: Session = Depends(get_db)):
    return calcular_rentabilidad(db)
