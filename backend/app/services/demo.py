"""Datos de ejemplo: un año de operación de un importador chico de producto Pokémon.

Sirven para mostrar el sistema con gráficos llenos. Son inventados, pero coherentes:
- cada lote llega unas tres semanas después de comprarlo y recién ahí se vende;
- nunca se vende más de lo que hay en stock;
- los precios de venta salen del costo real de cada lote más un margen variable;
- el dólar sube de a poco, como pasó en 2026.
Con la misma semilla siempre se generan los mismos datos.
"""
import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from ..models import (
    Canal,
    ComisionCanal,
    Cotizacion,
    EstadoLote,
    ItemLote,
    Lote,
    Producto,
    TipoProducto,
    Venta,
)
from . import canales
from .costos import GastosLote, ItemCompra, calcular_costos

DIAS_DE_HISTORIA = 365
DIAS_DE_VIAJE = 21

# nombre, tipo, idioma, expansión, stock mínimo, precio de compra en USD, cuánto se vende (peso)
CATALOGO = [
    ("Caja Aura Seeker (30 sobres)", TipoProducto.sellado, "japonés", "Aura Seeker", 3, "52", 9),
    ("Caja Terastal Festival ex", TipoProducto.sellado, "japonés", "Terastal Festival", 2, "61", 7),
    ("Caja MEGA Dream ex", TipoProducto.sellado, "japonés", "MEGA Dream ex", 2, "58", 6),
    ("Caja Inferno X", TipoProducto.sellado, "japonés", "Inferno X", 2, "49", 5),
    ("Caja 30th Celebration", TipoProducto.sellado, "japonés", "30th Celebration", 2, "88", 4),
    ("Elite Trainer Box Prismatic Evolutions", TipoProducto.sellado, "inglés", "Prismatic Evolutions", 2, "48", 5),
    ("Pikachu ex SAR", TipoProducto.carta, "japonés", "Terastal Festival", 0, "95", 2),
    ("Umbreon ex SAR", TipoProducto.carta, "japonés", "Terastal Festival", 0, "390", 1),
    ("Charizard ex SIR", TipoProducto.carta, "inglés", "Obsidian Flames", 0, "120", 2),
    ("Mew ex SAR", TipoProducto.carta, "japonés", "Pokémon Card 151", 0, "70", 2),
]
PROVEEDORES = ["Tienda en Tokio", "Distribuidor en Miami", "Mayorista en Osaka"]
CANALES_PESO = [(Canal.web, 4), (Canal.marketplace, 4), (Canal.presencial, 2)]
COMISIONES = {
    Canal.marketplace: (Decimal("0.14"), Decimal("1500")),
    Canal.web: (Decimal("0.05"), Decimal("0")),
    Canal.presencial: (Decimal("0"), Decimal("0")),
}


@dataclass
class _Partida:
    """Unidades de un producto que llegaron en un lote, con su costo unitario."""

    producto_id: int
    llega: date
    costo: Decimal
    quedan: int


def _dolar(dia: date, inicio: date, azar: random.Random) -> Decimal:
    """Dólar oficial de ejemplo: de 1.050 a unos 1.650 en un año, con algo de ruido."""
    avance = (dia - inicio).days / DIAS_DE_HISTORIA
    base = 1050 + 600 * avance
    return Decimal(str(round(base * (1 + azar.uniform(-0.01, 0.01)), 2)))


def _redondear_precio(valor: Decimal) -> Decimal:
    """Precios de venta redondeados a 500 pesos, como se publican."""
    return (valor / 500).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 500


def generar(db: Session, hoy: date | None = None, semilla: int = 2027) -> dict:
    """Carga un año de datos de ejemplo. La base tiene que estar vacía."""
    azar = random.Random(semilla)
    hoy = hoy or date.today()
    inicio = hoy - timedelta(days=DIAS_DE_HISTORIA)

    productos = [
        Producto(nombre=n, tipo=t, idioma=i, expansion=e, stock_minimo=m)
        for n, t, i, e, m, _, _ in CATALOGO
    ]
    db.add_all(productos)
    db.flush()
    precio_usd = {p.id: Decimal(fila[5]) for p, fila in zip(productos, CATALOGO)}
    peso = {p.id: fila[6] for p, fila in zip(productos, CATALOGO)}

    for canal, (comision, fijo) in COMISIONES.items():
        db.add(ComisionCanal(canal=canal, comision=comision, costo_fijo_ars=fijo))

    # Cotizaciones de los últimos 90 días, cuatro tipos.
    for i in range(90):
        dia = hoy - timedelta(days=89 - i)
        oficial = _dolar(dia, inicio, azar)
        tipos = {
            "oficial": (oficial - 50, oficial),
            "blue": (oficial * Decimal("1.02"), oficial * Decimal("1.04")),
            "tarjeta": (None, oficial * Decimal("1.30")),
            "mayorista": (oficial * Decimal("0.96"), oficial * Decimal("0.97")),
        }
        for tipo, (compra, venta) in tipos.items():
            db.add(
                Cotizacion(
                    fecha=dia,
                    tipo=tipo,
                    compra=compra.quantize(Decimal("0.01")) if compra is not None else None,
                    venta=venta.quantize(Decimal("0.01")),
                    fuente="demo",
                )
            )

    # Un lote cada mes, más o menos, más uno en viaje y uno recién pedido.
    partidas: list[_Partida] = []
    lotes = 0
    fecha = inicio - timedelta(days=DIAS_DE_VIAJE)
    sellados = [p for p in productos if p.tipo == TipoProducto.sellado]
    cartas = [p for p in productos if p.tipo == TipoProducto.carta]
    while fecha <= hoy - timedelta(days=2):
        llega = fecha + timedelta(days=DIAS_DE_VIAJE)
        if llega <= hoy:
            estado = EstadoLote.recibido
        elif fecha <= hoy - timedelta(days=5):
            estado = EstadoLote.en_transito
        else:
            estado = EstadoLote.pedido
        elegidos = azar.sample(sellados, 3) + azar.sample(cartas, azar.randint(0, 2))
        cantidades = {
            p.id: (azar.randint(10, 18) if p.tipo == TipoProducto.sellado else azar.randint(1, 3))
            for p in elegidos
        }
        precios = {
            p.id: (precio_usd[p.id] * Decimal(str(azar.uniform(0.92, 1.08)))).quantize(Decimal("0.01"))
            for p in elegidos
        }
        tipo_cambio = (_dolar(fecha, inicio, azar) * Decimal("1.30")).quantize(Decimal("0.01"))
        envio = Decimal(str(azar.randint(60, 140)))
        compra_usd = sum((precios[p.id] * cantidades[p.id] for p in elegidos), Decimal("0"))
        # Impuestos de courier de alrededor de la mitad del valor más el envío.
        impuestos = ((compra_usd + envio) * tipo_cambio * Decimal(str(azar.uniform(0.42, 0.55)))).quantize(
            Decimal("0.01")
        )
        otros = Decimal(str(azar.choice([0, 0, 8000, 15000])))
        lote = Lote(
            proveedor=azar.choice(PROVEEDORES),
            fecha_compra=fecha,
            estado=estado,
            tipo_cambio=tipo_cambio,
            costo_envio_usd=envio,
            impuestos_ars=impuestos,
            otros_gastos_ars=otros,
            items=[
                ItemLote(producto_id=p.id, cantidad=cantidades[p.id], precio_unitario_usd=precios[p.id])
                for p in elegidos
            ],
        )
        db.add(lote)
        lotes += 1
        if estado == EstadoLote.recibido:
            costos = calcular_costos(
                [ItemCompra(p.id, cantidades[p.id], precios[p.id]) for p in elegidos],
                GastosLote(tipo_cambio, envio, impuestos, otros),
            )
            partidas += [_Partida(c.producto_id, llega, c.costo_unitario_ars, c.cantidad) for c in costos]
        fecha += timedelta(days=32 + azar.randint(-4, 4))
    db.flush()

    # Ventas día por día, solo de lo que ya llegó y queda en stock (primero lo más viejo).
    ventas = 0
    for i in range(DIAS_DE_HISTORIA):
        dia = inicio + timedelta(days=i)
        # Las ventas crecen a lo largo del año, y diciembre vende más.
        ritmo = 0.6 + 1.0 * i / DIAS_DE_HISTORIA + (0.6 if dia.month == 12 else 0)
        for _ in range(_cuantas(azar, ritmo)):
            disponibles = [p for p in partidas if p.quedan > 0 and p.llega <= dia]
            if not disponibles:
                break
            ids = sorted({p.producto_id for p in disponibles})
            producto_id = azar.choices(ids, weights=[peso[x] for x in ids])[0]
            partida = min((p for p in disponibles if p.producto_id == producto_id), key=lambda p: p.llega)
            cantidad = min(partida.quedan, 1 if azar.random() < 0.8 else 2)
            partida.quedan -= cantidad
            canal = azar.choices([c for c, _ in CANALES_PESO], weights=[w for _, w in CANALES_PESO])[0]
            precio = _redondear_precio(partida.costo * Decimal(str(azar.uniform(1.28, 1.65))))
            config = canales.obtener(db, canal)
            db.add(
                Venta(
                    producto_id=producto_id,
                    fecha=dia,
                    cantidad=cantidad,
                    precio_unitario_ars=precio,
                    canal=canal,
                    comision_ars=canales.comision_de_venta(
                        precio * cantidad, config.comision, config.costo_fijo_ars
                    ),
                    # De vez en cuando una venta se cae y se anula.
                    anulada=azar.random() < 0.02,
                )
            )
            ventas += 1
    db.commit()
    return {"productos": len(productos), "lotes": lotes, "ventas": ventas}


def _cuantas(azar: random.Random, ritmo: float) -> int:
    """Cantidad de ventas de un día, alrededor de 'ritmo' en promedio."""
    entero = int(ritmo)
    return entero + (1 if azar.random() < ritmo - entero else 0) + (1 if azar.random() < 0.15 else 0) - (
        1 if entero and azar.random() < 0.25 else 0
    )
