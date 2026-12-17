from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services import cotizaciones
from ..services.cotizaciones import ClienteDolar, ErrorCotizacion, get_cliente_dolar

router = APIRouter(prefix="/cotizaciones", tags=["cotizaciones"])


@router.get("", response_model=list[schemas.Cotizacion])
def listar(
    tipo: str | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    db: Session = Depends(get_db),
):
    consulta = select(models.Cotizacion).order_by(
        models.Cotizacion.fecha.desc(), models.Cotizacion.tipo
    )
    if tipo:
        consulta = consulta.where(models.Cotizacion.tipo == tipo)
    if desde:
        consulta = consulta.where(models.Cotizacion.fecha >= desde)
    if hasta:
        consulta = consulta.where(models.Cotizacion.fecha <= hasta)
    return db.scalars(consulta.limit(500)).all()


@router.get("/ultima", response_model=schemas.Cotizacion)
def ultima(tipo: str | None = None, db: Session = Depends(get_db)):
    fila = cotizaciones.ultima(db, tipo)
    if fila is None:
        raise HTTPException(status_code=404, detail="Todavía no hay cotizaciones cargadas")
    return fila


@router.post("", response_model=schemas.Cotizacion, status_code=201)
def crear(datos: schemas.CotizacionCrear, db: Session = Depends(get_db)):
    fila = models.Cotizacion(**datos.model_dump(), fuente="manual")
    db.add(fila)
    db.commit()
    db.refresh(fila)
    return fila


@router.post("/actualizar", response_model=list[schemas.Cotizacion])
def actualizar(db: Session = Depends(get_db), cliente: ClienteDolar = Depends(get_cliente_dolar)):
    """Trae las cotizaciones del día desde la API pública y las guarda."""
    try:
        externas = cliente.obtener()
    except ErrorCotizacion as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return cotizaciones.guardar_externas(db, externas)
