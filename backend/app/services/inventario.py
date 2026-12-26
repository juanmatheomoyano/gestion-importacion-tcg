"""Stock y rentabilidad a partir de lotes recibidos y ventas registradas."""
from collections import defaultdict
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import EstadoLote, Lote, Producto, Venta
from .costos import (
    CostoItem,
    Desglose,
    GastosLote,
    ItemCompra,
    calcular_costos,
    costo_promedio_ponderado,
    desglosar,
)


def datos_de_lote(lote: Lote) -> tuple[list[ItemCompra], GastosLote]:
    items = [
        ItemCompra(i.producto_id, i.cantidad, Decimal(i.precio_unitario_usd)) for i in lote.items
    ]
    gastos = GastosLote(
        tipo_cambio=Decimal(lote.tipo_cambio),
        costo_envio_usd=Decimal(lote.costo_envio_usd),
        impuestos_ars=Decimal(lote.impuestos_ars),
        otros_gastos_ars=Decimal(lote.otros_gastos_ars),
    )
    return items, gastos


def costos_de_lote(lote: Lote) -> list[CostoItem]:
    return calcular_costos(*datos_de_lote(lote))


def desglose_de_lote(lote: Lote) -> Desglose:
    return desglosar(*datos_de_lote(lote))


def _costos_recibidos(db: Session) -> dict[int, list[CostoItem]]:
    """Costos por producto de todos los lotes que ya llegaron (solo eso cuenta como stock)."""
    lotes = db.scalars(
        select(Lote).where(Lote.estado == EstadoLote.recibido).options(selectinload(Lote.items))
    ).all()
    por_producto: dict[int, list[CostoItem]] = defaultdict(list)
    for lote in lotes:
        for costo in costos_de_lote(lote):
            por_producto[costo.producto_id].append(costo)
    return por_producto


def ventas_vigentes(db: Session) -> list[Venta]:
    """Las ventas que cuentan: las anuladas no restan stock ni suman a la rentabilidad."""
    return list(db.scalars(select(Venta).where(Venta.anulada.is_(False))).all())


def costos_recibidos(db: Session) -> dict[int, list[CostoItem]]:
    return _costos_recibidos(db)


def _vendido(db: Session) -> dict[int, int]:
    vendido: dict[int, int] = defaultdict(int)
    for venta in ventas_vigentes(db):
        vendido[venta.producto_id] += venta.cantidad
    return vendido


def calcular_stock(db: Session) -> list[dict]:
    costos = _costos_recibidos(db)
    vendido = _vendido(db)
    filas = []
    for producto in db.scalars(select(Producto).order_by(Producto.nombre)).all():
        lista = costos.get(producto.id, [])
        ingresado = sum(c.cantidad for c in lista)
        filas.append(
            {
                "producto_id": producto.id,
                "producto": producto.nombre,
                "ingresado": ingresado,
                "vendido": vendido.get(producto.id, 0),
                "disponible": ingresado - vendido.get(producto.id, 0),
                "costo_promedio_ars": costo_promedio_ponderado(lista),
                "stock_minimo": producto.stock_minimo,
            }
        )
    return filas


def disponible(db: Session, producto_id: int) -> int:
    lista = _costos_recibidos(db).get(producto_id, [])
    return sum(c.cantidad for c in lista) - _vendido(db).get(producto_id, 0)


def calcular_rentabilidad(db: Session) -> dict:
    costos = _costos_recibidos(db)
    ventas_total = Decimal("0")
    comisiones = Decimal("0")
    costo_vendido = Decimal("0")
    for venta in ventas_vigentes(db):
        ventas_total += Decimal(venta.precio_unitario_ars) * venta.cantidad
        comisiones += Decimal(venta.comision_ars or 0)
        costo_vendido += costo_promedio_ponderado(costos.get(venta.producto_id, [])) * venta.cantidad
    ganancia = ventas_total - comisiones - costo_vendido
    margen = (ganancia / ventas_total).quantize(Decimal("0.0001")) if ventas_total else Decimal("0")
    return {
        "ventas_ars": ventas_total.quantize(Decimal("0.01")),
        "comisiones_ars": comisiones.quantize(Decimal("0.01")),
        "costo_vendido_ars": costo_vendido.quantize(Decimal("0.01")),
        "ganancia_ars": ganancia.quantize(Decimal("0.01")),
        "margen_sobre_ventas": margen,
    }
