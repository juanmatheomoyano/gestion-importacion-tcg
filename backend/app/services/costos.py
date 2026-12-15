"""Cálculo del costo real de cada producto de un lote importado.

Reglas:
- El envío (en USD) se reparte entre los ítems en proporción a su valor de compra.
- Los impuestos y otros gastos (en ARS) se reparten con el mismo criterio.
- El costo en ARS se obtiene con el tipo de cambio del lote.

Son funciones puras, sin base de datos, para poder probarlas solas.
"""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class ItemCompra:
    producto_id: int
    cantidad: int
    precio_unitario_usd: Decimal


@dataclass(frozen=True)
class GastosLote:
    tipo_cambio: Decimal
    costo_envio_usd: Decimal = Decimal("0")
    impuestos_ars: Decimal = Decimal("0")
    otros_gastos_ars: Decimal = Decimal("0")


@dataclass(frozen=True)
class CostoItem:
    producto_id: int
    cantidad: int
    valor_compra_usd: Decimal
    envio_prorrateado_usd: Decimal
    gastos_prorrateados_ars: Decimal
    costo_total_ars: Decimal
    costo_unitario_ars: Decimal


def calcular_costos(items: list[ItemCompra], gastos: GastosLote) -> list[CostoItem]:
    if gastos.tipo_cambio <= 0:
        raise ValueError("El tipo de cambio tiene que ser mayor a cero")
    for item in items:
        if item.cantidad <= 0:
            raise ValueError("La cantidad de cada ítem tiene que ser mayor a cero")
        if item.precio_unitario_usd < 0:
            raise ValueError("El precio unitario no puede ser negativo")

    total_compra = sum((i.precio_unitario_usd * i.cantidad for i in items), Decimal("0"))
    gastos_ars = gastos.impuestos_ars + gastos.otros_gastos_ars
    resultado: list[CostoItem] = []

    for item in items:
        valor = item.precio_unitario_usd * item.cantidad
        # Si todo el lote costó 0 (por ejemplo, muestras), se reparte por unidades.
        if total_compra > 0:
            proporcion = valor / total_compra
        else:
            unidades = sum(i.cantidad for i in items)
            proporcion = Decimal(item.cantidad) / Decimal(unidades)

        envio = gastos.costo_envio_usd * proporcion
        gastos_item = gastos_ars * proporcion
        costo_total = (valor + envio) * gastos.tipo_cambio + gastos_item

        resultado.append(
            CostoItem(
                producto_id=item.producto_id,
                cantidad=item.cantidad,
                valor_compra_usd=_redondear(valor),
                envio_prorrateado_usd=_redondear(envio),
                gastos_prorrateados_ars=_redondear(gastos_item),
                costo_total_ars=_redondear(costo_total),
                costo_unitario_ars=_redondear(costo_total / item.cantidad),
            )
        )
    return resultado


def precio_sugerido(
    costo_unitario_ars: Decimal, margen: Decimal, comision_canal: Decimal = Decimal("0")
) -> Decimal:
    """Precio de venta para ganar `margen` sobre el costo después de pagar la comisión del canal.

    margen=0.40 significa 40 % sobre el costo. comision_canal=0.12 significa que el
    canal (por ejemplo un marketplace) se queda con el 12 % del precio.
    """
    if margen < 0:
        raise ValueError("El margen no puede ser negativo")
    if not (Decimal("0") <= comision_canal < Decimal("1")):
        raise ValueError("La comisión tiene que estar entre 0 y 1")
    return _redondear(costo_unitario_ars * (1 + margen) / (1 - comision_canal))


def costo_promedio_ponderado(costos: list[CostoItem]) -> Decimal:
    """Costo unitario promedio de un producto que llegó en varios lotes."""
    unidades = sum(c.cantidad for c in costos)
    if unidades == 0:
        return Decimal("0")
    total = sum((c.costo_total_ars for c in costos), Decimal("0"))
    return _redondear(total / unidades)
