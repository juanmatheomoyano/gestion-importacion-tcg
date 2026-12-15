"""Modelo de datos del sistema.

Producto: una carta suelta o un producto sellado (caja, sobre, ETB).
Lote: una compra de importación a un proveedor, con sus costos de envío,
impuestos y el tipo de cambio usado.
ItemLote: qué productos y cuántos vinieron en un lote, a qué precio en USD.
Venta: salida de stock por un canal, con precio en ARS.
"""
from datetime import date
from decimal import Decimal
from enum import Enum

from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

Dinero = Numeric(14, 2)
Tasa = Numeric(14, 4)


class TipoProducto(str, Enum):
    carta = "carta"
    sellado = "sellado"


class EstadoLote(str, Enum):
    pedido = "pedido"
    en_transito = "en_transito"
    recibido = "recibido"


class Canal(str, Enum):
    web = "web"
    marketplace = "marketplace"
    presencial = "presencial"


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[TipoProducto] = mapped_column(SAEnum(TipoProducto), default=TipoProducto.carta)
    idioma: Mapped[str] = mapped_column(String(10), default="JP")
    expansion: Mapped[str | None] = mapped_column(String(120))
    # Identificador de la carta en la API pública de catálogo, si viene de ahí.
    id_catalogo: Mapped[str | None] = mapped_column(String(60), unique=True)
    imagen_url: Mapped[str | None] = mapped_column(String(300))

    items: Mapped[list["ItemLote"]] = relationship(back_populates="producto")
    ventas: Mapped[list["Venta"]] = relationship(back_populates="producto")


class Lote(Base):
    __tablename__ = "lotes"

    id: Mapped[int] = mapped_column(primary_key=True)
    proveedor: Mapped[str] = mapped_column(String(120))
    fecha_compra: Mapped[date] = mapped_column(Date)
    estado: Mapped[EstadoLote] = mapped_column(SAEnum(EstadoLote), default=EstadoLote.pedido)
    # Pesos argentinos por cada dólar al momento de pagar.
    tipo_cambio: Mapped[Decimal] = mapped_column(Tasa)
    costo_envio_usd: Mapped[Decimal] = mapped_column(Dinero, default=Decimal("0"))
    impuestos_ars: Mapped[Decimal] = mapped_column(Dinero, default=Decimal("0"))
    otros_gastos_ars: Mapped[Decimal] = mapped_column(Dinero, default=Decimal("0"))

    items: Mapped[list["ItemLote"]] = relationship(
        back_populates="lote", cascade="all, delete-orphan"
    )


class ItemLote(Base):
    __tablename__ = "items_lote"

    id: Mapped[int] = mapped_column(primary_key=True)
    lote_id: Mapped[int] = mapped_column(ForeignKey("lotes.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    cantidad: Mapped[int]
    precio_unitario_usd: Mapped[Decimal] = mapped_column(Dinero)

    lote: Mapped[Lote] = relationship(back_populates="items")
    producto: Mapped[Producto] = relationship(back_populates="items")


class Venta(Base):
    __tablename__ = "ventas"

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    fecha: Mapped[date] = mapped_column(Date)
    cantidad: Mapped[int]
    precio_unitario_ars: Mapped[Decimal] = mapped_column(Dinero)
    canal: Mapped[Canal] = mapped_column(SAEnum(Canal), default=Canal.web)

    producto: Mapped[Producto] = relationship(back_populates="ventas")
