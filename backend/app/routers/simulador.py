from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..services import simulador

router = APIRouter(prefix="/simulador", tags=["simulador"])


@router.post("/importacion", response_model=schemas.Simulacion)
def simular_importacion(datos: schemas.SimulacionCrear, db: Session = Depends(get_db)):
    """Costo puesto y precio sugerido de una compra que todavía no se hizo. No guarda nada."""
    try:
        return simulador.simular(db, datos)
    except simulador.SinTipoDeCambio as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
