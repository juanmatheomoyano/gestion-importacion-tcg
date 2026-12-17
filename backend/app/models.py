"""Modelo de datos del sistema.

Producto: una carta suelta o un producto sellado (caja, sobre, ETB).
Lote: una compra de importación a un proveedor, con sus costos de envío,
impuestos y el tipo de cambio usado.
ItemLote: qué productos y cuántos vinieron en un lote, a qué precio en USD.
Venta: salida de stock por un canal, con precio en ARS y la comisión que cobra el canal.
Usuario: quién usa el sistema (administrador o vendedor).
ComisionCanal: cuánto cobra cada canal de venta, para el precio sugerido y la ganancia neta.
Cotizacion: valores del dólar guardados por fecha, para elegir el tipo de cambio de un lote.
"""
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, func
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


class Rol(str, Enum):
    admin = "admin"
    vendedor = "vendedor"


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
    # Debajo de esta cantidad disponible el sistema avisa que hay que reponer. 0 = sin aviso.
    stock_minimo: Mapped[int] = mapped_column(default=0, server_default="0")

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
    # Lo que se lleva el canal por esta venta, calculado al registrarla con la comisión vigente.
    comision_ars: Mapped[Decimal] = mapped_column(Dinero, default=Decimal("0"), server_default="0")
    anulada: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    producto: Mapped[Producto] = relationship(back_populates="ventas")
    usuario: Mapped["Usuario | None"] = relationship()

    @property
    def total_ars(self) -> Decimal:
        return Decimal(self.precio_unitario_ars) * self.cantidad


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    clave_hash: Mapped[str] = mapped_column(String(200))
    rol: Mapped[Rol] = mapped_column(SAEnum(Rol), default=Rol.vendedor)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    creado: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ComisionCanal(Base):
    __tablename__ = "comisiones_canal"

    canal: Mapped[Canal] = mapped_column(SAEnum(Canal), primary_key=True)
    # Porcentaje sobre el precio de venta, como fracción (0.13 = 13 %).
    comision: Mapped[Decimal] = mapped_column(Tasa, default=Decimal("0"))
    # Monto fijo por venta en ARS (por ejemplo, el cargo fijo de un marketplace).
    costo_fijo_ars: Mapped[Decimal] = mapped_column(Dinero, default=Decimal("0"))


class Cotizacion(Base):
    __tablename__ = "cotizaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[date] = mapped_column(Date)
    # oficial, blue, tarjeta, etc.
    tipo: Mapped[str] = mapped_column(String(30))
    compra: Mapped[Decimal | None] = mapped_column(Tasa)
    venta: Mapped[Decimal] = mapped_column(Tasa)
    fuente: Mapped[str] = mapped_column(String(60), default="manual")
