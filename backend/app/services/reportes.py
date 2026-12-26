"""Reportes para el tablero: ventas por mes, rentabilidad por producto, stock valorizado.

Todos los montos se calculan con el costo promedio ponderado de los lotes recibidos,
igual que la rentabilidad general, para que los números cierren entre sí.
"""
import csv
import io
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Canal, EstadoLote, Lote, Producto, TipoProducto, Venta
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


DIAS_COBERTURA = 90


def _vendidas_recientes(db: Session, hoy: date, dias: int = DIAS_COBERTURA) -> dict[int, int]:
    desde = hoy - timedelta(days=dias - 1)
    vendidas: dict[int, int] = defaultdict(int)
    for v in _filtrar(ventas_vigentes(db), desde, hoy):
        vendidas[v.producto_id] += v.cantidad
    return vendidas


def stock_valorizado(db: Session, hoy: date | None = None) -> list[dict]:
    """Stock a costo, con cuántos días alcanza al ritmo de venta de los últimos 90 días."""
    hoy = hoy or date.today()
    recientes = _vendidas_recientes(db, hoy)
    filas = []
    for s in calcular_stock(db):
        disponible = s["disponible"]
        vendidas = recientes.get(s["producto_id"], 0)
        cobertura = (
            int(Decimal(max(disponible, 0)) / (Decimal(vendidas) / DIAS_COBERTURA)) if vendidas else None
        )
        filas.append(
            {
                "producto_id": s["producto_id"],
                "producto": s["producto"],
                "disponible": disponible,
                "costo_promedio_ars": s["costo_promedio_ars"],
                "valor_ars": _q(Decimal(s["costo_promedio_ars"]) * max(disponible, 0)),
                "stock_minimo": s["stock_minimo"],
                "reponer": s["stock_minimo"] > 0 and disponible <= s["stock_minimo"],
                "vendidas_90_dias": vendidas,
                "dias_cobertura": cobertura,
            }
        )
    return filas


def _mes_anterior(mes: str) -> str:
    anio, m = (int(x) for x in mes.split("-"))
    return f"{anio - 1}-12" if m == 1 else f"{anio}-{m - 1:02d}"


def _variacion(actual: Decimal, anterior: Decimal) -> Decimal | None:
    """Cambio relativo contra el período anterior (0.25 = 25 % más). None si antes no hubo nada."""
    if not anterior:
        return None
    return ((actual - anterior) / abs(anterior)).quantize(Decimal("0.0001"))


def resumen(db: Session, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    mes = hoy.strftime("%Y-%m")
    meses = {m["mes"]: m for m in ventas_por_mes(db)}
    vacio = {"ventas_ars": _q(CERO), "ganancia_ars": _q(CERO), "unidades": 0, "comisiones_ars": _q(CERO)}
    del_mes = meses.get(mes, vacio)
    anterior = meses.get(_mes_anterior(mes), vacio)
    cantidad_ventas = sum(
        1 for v in ventas_vigentes(db) if v.fecha.strftime("%Y-%m") == mes
    )
    # Los últimos 12 meses incluyen el actual: de diciembre a diciembre son 13, por eso se resta 11.
    indice = hoy.year * 12 + hoy.month - 1 - 11
    primer_mes = f"{indice // 12}-{indice % 12 + 1:02d}"
    ultimos_12 = [m for m in meses.values() if primer_mes <= m["mes"] <= mes]
    ventas_12 = sum((m["ventas_ars"] for m in ultimos_12), CERO)
    ganancia_12 = sum((m["ganancia_ars"] for m in ultimos_12), CERO)

    valorizado = stock_valorizado(db, hoy)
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
        "ventas_mes_ars": del_mes["ventas_ars"],
        "ganancia_mes_ars": del_mes["ganancia_ars"],
        "unidades_mes": del_mes["unidades"],
        "operaciones_mes": cantidad_ventas,
        "ticket_promedio_ars": _q(del_mes["ventas_ars"] / cantidad_ventas) if cantidad_ventas else _q(CERO),
        "margen_mes": _margen(del_mes["ganancia_ars"], del_mes["ventas_ars"]),
        "ventas_mes_anterior_ars": anterior["ventas_ars"],
        "ganancia_mes_anterior_ars": anterior["ganancia_ars"],
        "unidades_mes_anterior": anterior["unidades"],
        "variacion_ventas": _variacion(del_mes["ventas_ars"], anterior["ventas_ars"]),
        "variacion_ganancia": _variacion(del_mes["ganancia_ars"], anterior["ganancia_ars"]),
        "ventas_12_meses_ars": _q(ventas_12),
        "ganancia_12_meses_ars": _q(ganancia_12),
        "margen_12_meses": _margen(ganancia_12, ventas_12),
        "stock_valorizado_ars": _q(sum((f["valor_ars"] for f in valorizado), CERO)),
        "unidades_en_stock": sum(max(f["disponible"], 0) for f in valorizado),
        "lotes_en_camino": len(en_camino),
        "usd_en_camino": _q(usd_en_camino),
        "productos_a_reponer": sum(1 for f in valorizado if f["reponer"]),
        "recargo_importacion": recargo_importacion(db),
        "ultima_cotizacion": cotizaciones.ultima(db),
    }


def ventas_por_dia(db: Session, hasta: date | None = None, dias: int = 30) -> list[dict]:
    """Ventas de cada día, con los días sin ventas en cero para que el gráfico no tenga huecos."""
    hasta = hasta or date.today()
    desde = hasta - timedelta(days=dias - 1)
    promedio = _costos_promedio(db)
    filas = {
        desde + timedelta(days=i): {"unidades": 0, "operaciones": 0, "ventas": CERO, "ganancia": CERO}
        for i in range(dias)
    }
    for v in _filtrar(ventas_vigentes(db), desde, hasta):
        fila = filas[v.fecha]
        monto = Decimal(v.precio_unitario_ars) * v.cantidad
        fila["unidades"] += v.cantidad
        fila["operaciones"] += 1
        fila["ventas"] += monto
        fila["ganancia"] += monto - Decimal(v.comision_ars or 0) - promedio.get(v.producto_id, CERO) * v.cantidad
    return [
        {
            "fecha": dia,
            "unidades": f["unidades"],
            "operaciones": f["operaciones"],
            "ventas_ars": _q(f["ventas"]),
            "ganancia_ars": _q(f["ganancia"]),
        }
        for dia, f in sorted(filas.items())
    ]


def ventas_por_tipo(db: Session, desde: date | None = None, hasta: date | None = None) -> list[dict]:
    """Cartas sueltas contra producto sellado: cuánto vende y cuánto deja cada uno."""
    promedio = _costos_promedio(db)
    tipos = {p.id: p.tipo for p in db.scalars(select(Producto)).all()}
    acumulado = {t: {"unidades": 0, "ventas": CERO, "ganancia": CERO} for t in TipoProducto}
    for v in _filtrar(ventas_vigentes(db), desde, hasta):
        fila = acumulado[tipos[v.producto_id]]
        monto = Decimal(v.precio_unitario_ars) * v.cantidad
        fila["unidades"] += v.cantidad
        fila["ventas"] += monto
        fila["ganancia"] += monto - Decimal(v.comision_ars or 0) - promedio.get(v.producto_id, CERO) * v.cantidad
    return [
        {
            "tipo": tipo,
            "unidades": f["unidades"],
            "ventas_ars": _q(f["ventas"]),
            "ganancia_ars": _q(f["ganancia"]),
            "margen_sobre_ventas": _margen(f["ganancia"], f["ventas"]),
        }
        for tipo, f in acumulado.items()
    ]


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
