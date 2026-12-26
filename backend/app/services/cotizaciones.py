"""Cotizaciones del dólar.

Se pueden cargar a mano o traer de una API pública (por defecto dolarapi.com).
La respuesta de GET {DOLAR_API_URL}/dolares es una lista con objetos
{"moneda", "casa", "nombre", "compra", "venta", "fechaActualizacion"}. El formato se
verificó contra la API real el 26/12/2026 (ver tests/datos/dolarapi_2026-12-24.json).
Si la API no responde o cambia el formato, el sistema sigue funcionando con
las cotizaciones cargadas a mano.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import DOLAR_API_URL
from ..models import Cotizacion

# Argentina no tiene horario de verano: UTC-3 todo el año.
HORA_ARGENTINA = timezone(timedelta(hours=-3), "ART")

TIPOS_CONOCIDOS = {"oficial", "blue", "bolsa", "contadoconliqui", "tarjeta", "mayorista", "cripto"}


class ErrorCotizacion(Exception):
    pass


@dataclass(frozen=True)
class CotizacionExterna:
    tipo: str
    compra: Decimal | None
    venta: Decimal
    fecha: date


def _decimal(valor) -> Decimal | None:
    if valor is None:
        return None
    try:
        return Decimal(str(valor))
    except InvalidOperation:
        return None


def _fecha(valor: str | None) -> date:
    """Fecha de la cotización en hora de Argentina.

    La API informa la hora en UTC: una cotización de las 22 h de Buenos Aires llega
    como la 1 h del día siguiente y quedaría en el día equivocado.
    """
    hoy = datetime.now(HORA_ARGENTINA).date()
    if not valor:
        return hoy
    try:
        momento = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return hoy
    if momento.tzinfo is None:
        return momento.date()
    return momento.astimezone(HORA_ARGENTINA).date()


class ClienteDolar:
    def __init__(self, http: httpx.Client | None = None):
        self.http = http or httpx.Client(base_url=DOLAR_API_URL, timeout=10)

    def obtener(self) -> list[CotizacionExterna]:
        try:
            resp = self.http.get("/dolares")
            resp.raise_for_status()
            datos = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ErrorCotizacion(f"No se pudo consultar la cotización: {exc}") from exc
        if not isinstance(datos, list):
            raise ErrorCotizacion("La API de cotizaciones devolvió un formato inesperado")
        resultado = []
        for fila in datos:
            if not isinstance(fila, dict):
                continue
            tipo = str(fila.get("casa", "")).lower()
            venta = _decimal(fila.get("venta"))
            if tipo not in TIPOS_CONOCIDOS or venta is None or venta <= 0:
                continue
            resultado.append(
                CotizacionExterna(
                    tipo=tipo,
                    compra=_decimal(fila.get("compra")),
                    venta=venta,
                    fecha=_fecha(fila.get("fechaActualizacion")),
                )
            )
        if not resultado:
            raise ErrorCotizacion("La API de cotizaciones no devolvió valores utilizables")
        return resultado


def get_cliente_dolar() -> ClienteDolar:
    return ClienteDolar()


def guardar_externas(db: Session, externas: list[CotizacionExterna]) -> list[Cotizacion]:
    """Guarda las cotizaciones traídas. Si ya hay una del mismo tipo y fecha, la actualiza."""
    guardadas = []
    for ext in externas:
        fila = db.scalar(
            select(Cotizacion).where(Cotizacion.tipo == ext.tipo, Cotizacion.fecha == ext.fecha)
        )
        if fila is None:
            fila = Cotizacion(tipo=ext.tipo, fecha=ext.fecha)
            db.add(fila)
        fila.compra = ext.compra
        fila.venta = ext.venta
        fila.fuente = "dolarapi"
        guardadas.append(fila)
    db.commit()
    for fila in guardadas:
        db.refresh(fila)
    return guardadas


def ultima(db: Session, tipo: str | None = None) -> Cotizacion | None:
    consulta = select(Cotizacion).order_by(Cotizacion.fecha.desc(), Cotizacion.id.desc())
    if tipo:
        consulta = consulta.where(Cotizacion.tipo == tipo)
    return db.scalars(consulta.limit(1)).first()
