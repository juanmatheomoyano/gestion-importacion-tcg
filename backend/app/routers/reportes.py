from datetime import date

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..models import EstadoLote
from ..services import reportes

router = APIRouter(prefix="/reportes", tags=["reportes"])


@router.get("/resumen", response_model=schemas.Resumen)
def resumen(db: Session = Depends(get_db)):
    return reportes.resumen(db)


@router.get("/ventas-por-mes", response_model=list[schemas.VentasMes])
def ventas_por_mes(desde: date | None = None, hasta: date | None = None, db: Session = Depends(get_db)):
    return reportes.ventas_por_mes(db, desde, hasta)


@router.get("/rentabilidad-por-producto", response_model=list[schemas.RentabilidadProducto])
def rentabilidad_por_producto(
    desde: date | None = None, hasta: date | None = None, db: Session = Depends(get_db)
):
    return reportes.rentabilidad_por_producto(db, desde, hasta)


@router.get("/rentabilidad-por-canal", response_model=list[schemas.RentabilidadCanal])
def rentabilidad_por_canal(
    desde: date | None = None, hasta: date | None = None, db: Session = Depends(get_db)
):
    return reportes.rentabilidad_por_canal(db, desde, hasta)


@router.get("/costos-por-lote", response_model=list[schemas.CostoPorLote])
def costos_por_lote(estado: EstadoLote | None = None, db: Session = Depends(get_db)):
    return [
        {**fila, "desglose": schemas.Desglose(**fila["desglose"].__dict__)}
        for fila in reportes.costos_por_lote(db, estado)
    ]


@router.get("/stock-valorizado", response_model=list[schemas.StockValorizado])
def stock_valorizado(solo_reponer: bool = False, db: Session = Depends(get_db)):
    filas = reportes.stock_valorizado(db)
    return [f for f in filas if f["reponer"]] if solo_reponer else filas


@router.get("/ventas.csv", response_class=Response)
def ventas_csv(desde: date | None = None, hasta: date | None = None, db: Session = Depends(get_db)):
    contenido = reportes.ventas_csv(db, desde, hasta)
    # El BOM hace que Excel reconozca los acentos.
    return Response(
        content="\ufeff" + contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ventas.csv"'},
    )
