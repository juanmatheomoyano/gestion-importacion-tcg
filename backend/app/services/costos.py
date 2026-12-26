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
    costo_unitario_ars: Decimal,
    margen: Decimal,
    comision_canal: Decimal = Decimal("0"),
    costo_fijo_ars: Decimal = Decimal("0"),
) -> Decimal:
    """Precio de venta para ganar `margen` sobre el costo después de pagar el canal.

    margen=0.40 significa 40 % sobre el costo. comision_canal=0.12 significa que el
    canal (por ejemplo un marketplace) se queda con el 12 % del precio. costo_fijo_ars
    es lo que el canal cobra por venta además del porcentaje (se calcula por unidad).
    """
    if margen < 0:
        raise ValueError("El margen no puede ser negativo")
    if not (Decimal("0") <= comision_canal < Decimal("1")):
        raise ValueError("La comisión tiene que estar entre 0 y 1")
    if costo_fijo_ars < 0:
        raise ValueError("El costo fijo no puede ser negativo")
    return _redondear(
        (costo_unitario_ars * (1 + margen) + costo_fijo_ars) / (1 - comision_canal)
    )


@dataclass(frozen=True)
class Desglose:
    """De qué está hecho el costo puesto de un lote, todo en ARS."""

    unidades: int
    compra_ars: Decimal
    envio_ars: Decimal
    impuestos_ars: Decimal
    otros_gastos_ars: Decimal
    total_ars: Decimal
    costo_promedio_unidad_ars: Decimal
    recargo_importacion: Decimal


def desglosar(items: list[ItemCompra], gastos: GastosLote) -> Desglose:
    """Separa el costo del lote en compra, envío, impuestos y otros gastos.

    recargo_importacion es cuánto se agrega por traerlo, sobre el precio de compra:
    0.35 significa que el producto puesto en Argentina cuesta 35 % más que lo que se
    pagó al proveedor. Sirve para comparar proveedores y vías de envío.
    """
    if gastos.tipo_cambio <= 0:
        raise ValueError("El tipo de cambio tiene que ser mayor a cero")
    compra_usd = sum((i.precio_unitario_usd * i.cantidad for i in items), Decimal("0"))
    unidades = sum(i.cantidad for i in items)
    compra = compra_usd * gastos.tipo_cambio
    envio = gastos.costo_envio_usd * gastos.tipo_cambio
    total = compra + envio + gastos.impuestos_ars + gastos.otros_gastos_ars
    recargo = ((total - compra) / compra).quantize(Decimal("0.0001")) if compra else Decimal("0")
    return Desglose(
        unidades=unidades,
        compra_ars=_redondear(compra),
        envio_ars=_redondear(envio),
        impuestos_ars=_redondear(gastos.impuestos_ars),
        otros_gastos_ars=_redondear(gastos.otros_gastos_ars),
        total_ars=_redondear(total),
        costo_promedio_unidad_ars=_redondear(total / unidades) if unidades else Decimal("0.00"),
        recargo_importacion=recargo,
    )


def costo_promedio_ponderado(costos: list[CostoItem]) -> Decimal:
    """Costo unitario promedio de un producto que llegó en varios lotes."""
    unidades = sum(c.cantidad for c in costos)
    if unidades == 0:
        return Decimal("0")
    total = sum((c.costo_total_ars for c in costos), Decimal("0"))
    return _redondear(total / unidades)
