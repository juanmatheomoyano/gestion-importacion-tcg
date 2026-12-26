"""Simulador de compra: cuánto cuesta un pedido puesto en Argentina antes de hacerlo.

Usa las mismas reglas que un lote real (services/costos.py), así el número que se
ve antes de comprar coincide con el que se ve después, cuando se carga el lote.
"""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from .. import schemas
from . import canales, cotizaciones
from .costos import GastosLote, ItemCompra, calcular_costos, desglosar, precio_sugerido

CENTAVO = Decimal("0.01")


class SinTipoDeCambio(Exception):
    pass


@dataclass(frozen=True)
class TipoDeCambio:
    valor: Decimal
    origen: str


def elegir_tipo_cambio(db: Session, datos: schemas.SimulacionCrear) -> TipoDeCambio:
    if datos.tipo_cambio is not None:
        return TipoDeCambio(datos.tipo_cambio, "manual")
    cot = cotizaciones.ultima(db, datos.tipo_cotizacion)
    if cot is None:
        raise SinTipoDeCambio(
            f"No hay cotizaciones de tipo '{datos.tipo_cotizacion}'. "
            "Indicá el tipo de cambio o actualizá las cotizaciones."
        )
    return TipoDeCambio(Decimal(cot.venta), f"{cot.tipo} del {cot.fecha.isoformat()}")


def simular(db: Session, datos: schemas.SimulacionCrear) -> schemas.Simulacion:
    tc = elegir_tipo_cambio(db, datos)
    compra_usd = sum((i.precio_unitario_usd * i.cantidad for i in datos.items), Decimal("0"))
    # Los impuestos se calculan sobre compra más envío, que es como suele liquidar la aduana
    # (valor CIF). Si se conocen en pesos, se suman a mano.
    impuestos = (
        (compra_usd + datos.costo_envio_usd) * tc.valor * datos.impuestos_pct + datos.impuestos_ars
    ).quantize(CENTAVO, rounding=ROUND_HALF_UP)

    comision, costo_fijo = Decimal("0"), Decimal("0")
    if datos.canal:
        config = canales.obtener(db, datos.canal)
        comision, costo_fijo = Decimal(config.comision), Decimal(config.costo_fijo_ars)

    items = [
        ItemCompra(indice, i.cantidad, i.precio_unitario_usd) for indice, i in enumerate(datos.items)
    ]
    gastos = GastosLote(
        tipo_cambio=tc.valor,
        costo_envio_usd=datos.costo_envio_usd,
        impuestos_ars=impuestos,
        otros_gastos_ars=datos.otros_gastos_ars,
    )
    resultado = []
    for costo in calcular_costos(items, gastos):
        original = datos.items[costo.producto_id]
        equilibrio = precio_sugerido(costo.costo_unitario_ars, Decimal("0"), comision, costo_fijo)
        sugerido = precio_sugerido(costo.costo_unitario_ars, datos.margen, comision, costo_fijo)
        resultado.append(
            schemas.ItemSimuladoResultado(
                descripcion=original.descripcion,
                cantidad=original.cantidad,
                costo_unitario_ars=costo.costo_unitario_ars,
                precio_equilibrio_ars=equilibrio,
                precio_sugerido_ars=sugerido,
                # Lo que queda por unidad vendida al precio sugerido, después de pagar el canal.
                ganancia_unitaria_ars=(
                    sugerido * (1 - comision) - costo_fijo - costo.costo_unitario_ars
                ).quantize(CENTAVO, rounding=ROUND_HALF_UP),
            )
        )
    return schemas.Simulacion(
        tipo_cambio=tc.valor,
        origen_tipo_cambio=tc.origen,
        impuestos_ars=impuestos,
        comision_canal=comision,
        costo_fijo_canal_ars=costo_fijo,
        margen=datos.margen,
        desglose=schemas.Desglose(**desglosar(items, gastos).__dict__),
        items=resultado,
    )
