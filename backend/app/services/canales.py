"""Comisiones de los canales de venta.

Cada canal (web propia, marketplace, venta presencial) puede cobrar un porcentaje
del precio y un cargo fijo por venta. Se usan para dos cosas:
- registrar cuánto se llevó el canal en cada venta, y
- calcular el precio sugerido de un producto según dónde se va a vender.
"""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from ..models import Canal, ComisionCanal

CENTAVO = Decimal("0.01")


def obtener(db: Session, canal: Canal) -> ComisionCanal:
    """La comisión configurada para el canal, o una vacía (0 %) si nunca se cargó."""
    fila = db.get(ComisionCanal, canal)
    if fila is None:
        return ComisionCanal(canal=canal, comision=Decimal("0"), costo_fijo_ars=Decimal("0"))
    return fila


def listar(db: Session) -> list[ComisionCanal]:
    return [obtener(db, canal) for canal in Canal]


def guardar(db: Session, canal: Canal, comision: Decimal, costo_fijo_ars: Decimal) -> ComisionCanal:
    fila = db.get(ComisionCanal, canal)
    if fila is None:
        fila = ComisionCanal(canal=canal)
        db.add(fila)
    fila.comision = comision
    fila.costo_fijo_ars = costo_fijo_ars
    db.commit()
    db.refresh(fila)
    return fila


def comision_de_venta(total_ars: Decimal, comision: Decimal, costo_fijo_ars: Decimal) -> Decimal:
    """Lo que cobra el canal por una venta de 'total_ars'."""
    if total_ars <= 0:
        return Decimal("0.00")
    monto = total_ars * Decimal(comision) + Decimal(costo_fijo_ars)
    return monto.quantize(CENTAVO, rounding=ROUND_HALF_UP)
