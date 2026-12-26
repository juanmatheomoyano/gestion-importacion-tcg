"""Reportes para el tablero: ventas por mes, rentabilidad por producto, stock valorizado.

Todos los montos se calculan con el costo promedio ponderado de los lotes recibidos,
igual que la rentabilidad general, para que los números cierren entre sí.
"""
import csv
import io
from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Canal, EstadoLote, Lote, Producto, Venta
from . import cotizaciones
from .costos import costo_promedio_ponderado
from .inventario import calcular_stock, costos_recibidos, desglose_de_lote, ventas_vigentes

CENTAVO = Decimal("0.01")
CERO = Decimal("0")


def _q(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO)


def _margen(ganancia: Decimal, ventas: Decimal) -> Decimal:
    return (ganancia / ventas).quantize(Decimal("0.0001")) if ventas else CERO


def _costos_promedio(db: Session) -> dict[int, Decimal]:
    return {pid: costo_promedio_ponderado(lista) for pid, lista in costos_recibidos(db).items()}


def _filtrar(ventas: list[Venta], desde: date | None, hasta: date | None) -> list[Venta]:
    return [
        v for v in ventas if (desde is None or v.fecha >= desde) and (hasta is None or v.fecha <= hasta)
    ]


def ventas_por_mes(db: Session, desde: date | None = None, hasta: date | None = None) -> list[dict]:
    promedio = _costos_promedio(db)
    meses: dict[str, dict] = defaultdict(
        lambda: {"unidades": 0, "ventas": CERO, "comisiones": CERO, "costo": CERO}
    )
    for v in _filtrar(ventas_vigentes(db), desde, hasta):
        fila = meses[v.fecha.strftime("%Y-%m")]
        fila["unidades"] += v.cantidad
        fila["ventas"] += Decimal(v.precio_unitario_ars) * v.cantidad
        fila["comisiones"] += Decimal(v.comision_ars or 0)
        fila["costo"] += promedio.get(v.producto_id, CERO) * v.cantidad
    return [
        {
            "mes": mes,
            "unidades": f["unidades"],
            "ventas_ars": _q(f["ventas"]),
            "comisiones_ars": _q(f["comisiones"]),
            "costo_ars": _q(f["costo"]),
            "ganancia_ars": _q(f["ventas"] - f["comisiones"] - f["costo"]),
        }
        for mes, f in sorted(meses.items())
    ]


def rentabilidad_por_producto(
    db: Session, desde: date | None = None, hasta: date | None = None
) -> list[dict]:
    promedio = _costos_promedio(db)
    nombres = {p.id: p.nombre for p in db.scalars(select(Producto)).all()}
    acumulado: dict[int, dict] = defaultdict(
        lambda: {"unidades": 0, "ventas": CERO, "comisiones": CERO, "costo": CERO}
    )
    for v in _filtrar(ventas_vigentes(db), desde, hasta):
        fila = acumulado[v.producto_id]
        fila["unidades"] += v.cantidad
        fila["ventas"] += Decimal(v.precio_unitario_ars) * v.cantidad
        fila["comisiones"] += Decimal(v.comision_ars or 0)
        fila["costo"] += promedio.get(v.producto_id, CERO) * v.cantidad
    filas = []
    for pid, f in acumulado.items():
        ganancia = f["ventas"] - f["comisiones"] - f["costo"]
        filas.append(
            {
                "producto_id": pid,
                "producto": nombres.get(pid, f"#{pid}"),
                "unidades": f["unidades"],
                "ventas_ars": _q(f["ventas"]),
                "costo_ars": _q(f["costo"]),
                "comisiones_ars": _q(f["comisiones"]),
                "ganancia_ars": _q(ganancia),
                "margen_sobre_ventas": _margen(ganancia, f["ventas"]),
            }
        )
    # Primero lo que más ganancia dejó.
    return sorted(filas, key=lambda f: f["ganancia_ars"], reverse=True)


def rentabilidad_por_canal(
    db: Session, desde: date | None = None, hasta: date | None = None
) -> list[dict]:
    """Cuánto deja cada canal después de su comisión y del costo de lo vendido."""
    promedio = _costos_promedio(db)
    acumulado = {
        canal: {"ventas": 0, "unidades": 0, "monto": CERO, "comisiones": CERO, "costo": CERO}
        for canal in Canal
    }
    for v in _filtrar(ventas_vigentes(db), desde, hasta):
        fila = acumulado[v.canal]
        fila["ventas"] += 1
        fila["unidades"] += v.cantidad
        fila["monto"] += Decimal(v.precio_unitario_ars) * v.cantidad
        fila["comisiones"] += Decimal(v.comision_ars or 0)
        fila["costo"] += promedio.get(v.producto_id, CERO) * v.cantidad
    filas = []
    for canal, f in acumulado.items():
        ganancia = f["monto"] - f["comisiones"] - f["costo"]
        filas.append(
            {
                "canal": canal,
                "ventas": f["ventas"],
                "unidades": f["unidades"],
                "ventas_ars": _q(f["monto"]),
                "comisiones_ars": _q(f["comisiones"]),
                "costo_ars": _q(f["costo"]),
                "ganancia_ars": _q(ganancia),
                "margen_sobre_ventas": _margen(ganancia, f["monto"]),
            }
        )
    return sorted(filas, key=lambda f: f["ganancia_ars"], reverse=True)


def costos_por_lote(db: Session, estado: EstadoLote | None = None) -> list[dict]:
    """Costo puesto de cada lote, separado en compra, envío, impuestos y otros gastos."""
    consulta = select(Lote).options(selectinload(Lote.items)).order_by(
        Lote.fecha_compra.desc(), Lote.id.desc()
    )
    if estado:
        consulta = consulta.where(Lote.estado == estado)
    return [
        {
            "lote_id": lote.id,
            "proveedor": lote.proveedor,
            "fecha_compra": lote.fecha_compra,
            "estado": lote.estado,
            "tipo_cambio": lote.tipo_cambio,
            "desglose": desglose_de_lote(lote),
        }
        for lote in db.scalars(consulta).all()
        if lote.items
    ]


def recargo_importacion(db: Session) -> Decimal:
    """Recargo promedio de los lotes recibidos, ponderado por lo que se pagó en cada uno."""
    compra = total = CERO
    for fila in costos_por_lote(db, EstadoLote.recibido):
        compra += fila["desglose"].compra_ars
        total += fila["desglose"].total_ars
    return ((total - compra) / compra).quantize(Decimal("0.0001")) if compra else CERO


def stock_valorizado(db: Session) -> list[dict]:
    filas = []
    for s in calcular_stock(db):
        disponible = s["disponible"]
        filas.append(
            {
                "producto_id": s["producto_id"],
                "producto": s["producto"],
                "disponible": disponible,
                "costo_promedio_ars": s["costo_promedio_ars"],
                "valor_ars": _q(Decimal(s["costo_promedio_ars"]) * max(disponible, 0)),
                "stock_minimo": s["stock_minimo"],
                "reponer": s["stock_minimo"] > 0 and disponible <= s["stock_minimo"],
            }
        )
    return filas


def resumen(db: Session, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    mes = hoy.strftime("%Y-%m")
    del_mes = next((m for m in ventas_por_mes(db) if m["mes"] == mes), None)
    valorizado = stock_valorizado(db)
    en_camino = db.scalars(
        select(Lote)
        .where(Lote.estado.in_([EstadoLote.pedido, EstadoLote.en_transito]))
        .options(selectinload(Lote.items))
    ).all()
    usd_en_camino = sum(
        (Decimal(i.precio_unitario_usd) * i.cantidad for lote in en_camino for i in lote.items), CERO
    ) + sum((Decimal(lote.costo_envio_usd) for lote in en_camino), CERO)
    return {
        "mes": mes,
        "ventas_mes_ars": del_mes["ventas_ars"] if del_mes else _q(CERO),
        "ganancia_mes_ars": del_mes["ganancia_ars"] if del_mes else _q(CERO),
        "unidades_mes": del_mes["unidades"] if del_mes else 0,
        "stock_valorizado_ars": _q(sum((f["valor_ars"] for f in valorizado), CERO)),
        "unidades_en_stock": sum(max(f["disponible"], 0) for f in valorizado),
        "lotes_en_camino": len(en_camino),
        "usd_en_camino": _q(usd_en_camino),
        "productos_a_reponer": sum(1 for f in valorizado if f["reponer"]),
        "recargo_importacion": recargo_importacion(db),
        "ultima_cotizacion": cotizaciones.ultima(db),
    }


def ventas_csv(db: Session, desde: date | None = None, hasta: date | None = None) -> str:
    """Todas las ventas (incluidas las anuladas, marcadas) en CSV, para abrir en Excel."""
    ventas = db.scalars(
        select(Venta).options(selectinload(Venta.producto)).order_by(Venta.fecha, Venta.id)
    ).all()
    salida = io.StringIO()
    # Punto y coma porque Excel en español usa la coma como separador decimal.
    escritor = csv.writer(salida, delimiter=";")
    escritor.writerow(
        ["id", "fecha", "producto", "canal", "cantidad", "precio_unitario_ars", "total_ars",
         "comision_ars", "anulada"]
    )
    for v in _filtrar(list(ventas), desde, hasta):
        escritor.writerow(
            [
                v.id,
                v.fecha.isoformat(),
                v.producto.nombre,
                v.canal.value,
                v.cantidad,
                str(Decimal(v.precio_unitario_ars).quantize(CENTAVO)).replace(".", ","),
                str(_q(v.total_ars)).replace(".", ","),
                str(Decimal(v.comision_ars or 0).quantize(CENTAVO)).replace(".", ","),
                "sí" if v.anulada else "no",
            ]
        )
    return salida.getvalue()
