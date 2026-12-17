from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import solo_admin, usuario_actual
from ..database import get_db
from ..services import canales
from ..services.inventario import calcular_rentabilidad, calcular_stock, disponible

router = APIRouter(tags=["ventas y stock"])


@router.get("/ventas", response_model=list[schemas.Venta])
def listar(
    desde: date | None = None,
    hasta: date | None = None,
    canal: models.Canal | None = None,
    incluir_anuladas: bool = False,
    db: Session = Depends(get_db),
):
    consulta = select(models.Venta).order_by(models.Venta.fecha.desc(), models.Venta.id.desc())
    if desde:
        consulta = consulta.where(models.Venta.fecha >= desde)
    if hasta:
        consulta = consulta.where(models.Venta.fecha <= hasta)
    if canal:
        consulta = consulta.where(models.Venta.canal == canal)
    if not incluir_anuladas:
        consulta = consulta.where(models.Venta.anulada.is_(False))
    return db.scalars(consulta).all()


@router.post("/ventas", response_model=schemas.Venta, status_code=201)
def registrar(
    datos: schemas.VentaCrear,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(usuario_actual),
):
    if not db.get(models.Producto, datos.producto_id):
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    hay = disponible(db, datos.producto_id)
    if datos.cantidad > hay:
        raise HTTPException(status_code=409, detail=f"Stock insuficiente: hay {hay}")
    config = canales.obtener(db, datos.canal)
    total = Decimal(datos.precio_unitario_ars) * datos.cantidad
    venta = models.Venta(
        **datos.model_dump(),
        comision_ars=canales.comision_de_venta(total, config.comision, config.costo_fijo_ars),
        usuario_id=usuario.id,
    )
    db.add(venta)
    db.commit()
    db.refresh(venta)
    return venta


@router.patch(
    "/ventas/{venta_id}/anular", response_model=schemas.Venta, dependencies=[Depends(solo_admin)]
)
def anular(venta_id: int, db: Session = Depends(get_db)):
    """Anula una venta cargada por error. No se borra: queda marcada y deja de contar."""
    venta = db.get(models.Venta, venta_id)
    if venta is None:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if venta.anulada:
        raise HTTPException(status_code=409, detail="La venta ya estaba anulada")
    venta.anulada = True
    db.commit()
    db.refresh(venta)
    return venta


@router.get("/stock", response_model=list[schemas.Stock])
def stock(solo_con_stock: bool = Query(default=False), db: Session = Depends(get_db)):
    filas = calcular_stock(db)
    if solo_con_stock:
        filas = [f for f in filas if f["disponible"] > 0]
    return filas


@router.get("/rentabilidad", response_model=schemas.Rentabilidad)
def rentabilidad(db: Session = Depends(get_db)):
    return calcular_rentabilidad(db)
