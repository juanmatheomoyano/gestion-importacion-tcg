from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .models import Canal, EstadoLote, TipoProducto


class ProductoCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    tipo: TipoProducto = TipoProducto.carta
    idioma: str = "JP"
    expansion: str | None = None
    id_catalogo: str | None = None
    imagen_url: str | None = None


class Producto(ProductoCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ItemLoteCrear(BaseModel):
    producto_id: int
    cantidad: int = Field(gt=0)
    precio_unitario_usd: Decimal = Field(ge=0)


class ItemLote(ItemLoteCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int


class LoteCrear(BaseModel):
    proveedor: str = Field(min_length=1, max_length=120)
    fecha_compra: date
    tipo_cambio: Decimal = Field(gt=0, description="ARS por cada USD")
    costo_envio_usd: Decimal = Field(default=Decimal("0"), ge=0)
    impuestos_ars: Decimal = Field(default=Decimal("0"), ge=0)
    otros_gastos_ars: Decimal = Field(default=Decimal("0"), ge=0)
    items: list[ItemLoteCrear] = Field(min_length=1)


class Lote(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    proveedor: str
    fecha_compra: date
    estado: EstadoLote
    tipo_cambio: Decimal
    costo_envio_usd: Decimal
    impuestos_ars: Decimal
    otros_gastos_ars: Decimal
    items: list[ItemLote]


class CambioEstado(BaseModel):
    estado: EstadoLote


class CostoItem(BaseModel):
    producto_id: int
    producto: str
    cantidad: int
    valor_compra_usd: Decimal
    envio_prorrateado_usd: Decimal
    gastos_prorrateados_ars: Decimal
    costo_total_ars: Decimal
    costo_unitario_ars: Decimal
    precio_sugerido_ars: Decimal


class CostosLote(BaseModel):
    lote_id: int
    margen: Decimal
    comision_canal: Decimal
    costo_total_ars: Decimal
    items: list[CostoItem]


class VentaCrear(BaseModel):
    producto_id: int
    fecha: date
    cantidad: int = Field(gt=0)
    precio_unitario_ars: Decimal = Field(ge=0)
    canal: Canal = Canal.web


class Venta(VentaCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int


class Stock(BaseModel):
    producto_id: int
    producto: str
    ingresado: int
    vendido: int
    disponible: int
    costo_promedio_ars: Decimal


class Rentabilidad(BaseModel):
    ventas_ars: Decimal
    costo_vendido_ars: Decimal
    ganancia_ars: Decimal
    margen_sobre_ventas: Decimal


class CartaCatalogo(BaseModel):
    id_catalogo: str
    nombre: str
    expansion: str | None
    numero: str | None
    imagen_url: str | None
