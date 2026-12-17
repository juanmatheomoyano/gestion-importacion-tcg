from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import solo_admin
from ..database import get_db
from ..services import canales

router = APIRouter(prefix="/canales", tags=["canales de venta"])


@router.get("", response_model=list[schemas.ComisionCanal])
def listar(db: Session = Depends(get_db)):
    return canales.listar(db)


@router.put("/{canal}", response_model=schemas.ComisionCanal, dependencies=[Depends(solo_admin)])
def guardar(canal: models.Canal, datos: schemas.ComisionCanalModificar, db: Session = Depends(get_db)):
    return canales.guardar(db, canal, datos.comision, datos.costo_fijo_ars)
