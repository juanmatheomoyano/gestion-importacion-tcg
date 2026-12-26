from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from .models import Canal, EstadoLote, Rol, TipoProducto


class ProductoCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    tipo: TipoProducto = TipoProducto.carta
    idioma: str = "JP"
    expansion: str | None = None
    id_catalogo: str | None = None
    imagen_url: str | None = None
    stock_minimo: int = Field(default=0, ge=0)


class ProductoModificar(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=200)
    tipo: TipoProducto | None = None
    idioma: str | None = None
    expansion: str | None = None
    imagen_url: str | None = None
    stock_minimo: int | None = Field(default=None, ge=0)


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


class Desglose(BaseModel):
    unidades: int
    compra_ars: Decimal
    envio_ars: Decimal
    impuestos_ars: Decimal
    otros_gastos_ars: Decimal
    total_ars: Decimal
    costo_promedio_unidad_ars: Decimal
    recargo_importacion: Decimal


class CostosLote(BaseModel):
    lote_id: int
    margen: Decimal
    comision_canal: Decimal
    costo_fijo_canal_ars: Decimal = Decimal("0")
    costo_total_ars: Decimal
    desglose: Desglose
    items: list[CostoItem]


class ItemSimulado(BaseModel):
    descripcion: str = Field(min_length=1, max_length=200)
    cantidad: int = Field(gt=0)
    precio_unitario_usd: Decimal = Field(ge=0)


class SimulacionCrear(BaseModel):
    """Una compra que todavía no se hizo, para saber cuánto cuesta puesta y a cuánto venderla."""

    items: list[ItemSimulado] = Field(min_length=1, max_length=50)
    costo_envio_usd: Decimal = Field(default=Decimal("0"), ge=0)
    impuestos_pct: Decimal = Field(
        default=Decimal("0"), ge=0, le=5,
        description="Impuestos como proporción del valor de compra más envío (0.5 = 50 %)",
    )
    impuestos_ars: Decimal = Field(default=Decimal("0"), ge=0, description="Impuestos en pesos, si se conocen")
    otros_gastos_ars: Decimal = Field(default=Decimal("0"), ge=0)
    tipo_cambio: Decimal | None = Field(default=None, gt=0)
    tipo_cotizacion: str = Field(
        default="tarjeta", description="Cotización a usar si no se indica el tipo de cambio"
    )
    margen: Decimal = Field(default=Decimal("0.40"), ge=0)
    canal: Canal | None = None


class ItemSimuladoResultado(BaseModel):
    descripcion: str
    cantidad: int
    costo_unitario_ars: Decimal
    precio_equilibrio_ars: Decimal
    precio_sugerido_ars: Decimal
    ganancia_unitaria_ars: Decimal


class Simulacion(BaseModel):
    tipo_cambio: Decimal
    origen_tipo_cambio: str
    impuestos_ars: Decimal
    comision_canal: Decimal
    costo_fijo_canal_ars: Decimal
    margen: Decimal
    desglose: Desglose
    items: list[ItemSimuladoResultado]


class VentaCrear(BaseModel):
    producto_id: int
    fecha: date
    cantidad: int = Field(gt=0)
    precio_unitario_ars: Decimal = Field(ge=0)
    canal: Canal = Canal.web


class Venta(VentaCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int
    comision_ars: Decimal
    total_ars: Decimal
    anulada: bool
    usuario_id: int | None = None


class Stock(BaseModel):
    producto_id: int
    producto: str
    ingresado: int
    vendido: int
    disponible: int
    costo_promedio_ars: Decimal
    stock_minimo: int = 0


class Rentabilidad(BaseModel):
    ventas_ars: Decimal
    comisiones_ars: Decimal
    costo_vendido_ars: Decimal
    ganancia_ars: Decimal
    margen_sobre_ventas: Decimal


class CartaCatalogo(BaseModel):
    id_catalogo: str
    nombre: str
    expansion: str | None
    numero: str | None
    imagen_url: str | None


# --- Usuarios y acceso ---


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    clave: str = Field(min_length=1)


class Usuario(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    nombre: str
    rol: Rol
    activo: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: Usuario


class UsuarioCrear(BaseModel):
    email: str = Field(min_length=3, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    nombre: str = Field(min_length=1, max_length=120)
    clave: str = Field(min_length=8)
    rol: Rol = Rol.vendedor


class UsuarioModificar(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    rol: Rol | None = None
    activo: bool | None = None
    clave: str | None = Field(default=None, min_length=8)


class CambioClave(BaseModel):
    clave_actual: str
    clave_nueva: str = Field(min_length=8)


# --- Canales de venta ---


class ComisionCanal(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    canal: Canal
    comision: Decimal = Field(ge=0, lt=1, description="Fracción del precio: 0.13 = 13 %")
    costo_fijo_ars: Decimal = Field(default=Decimal("0"), ge=0)


class ComisionCanalModificar(BaseModel):
    comision: Decimal = Field(ge=0, lt=1)
    costo_fijo_ars: Decimal = Field(default=Decimal("0"), ge=0)


# --- Cotizaciones del dólar ---


class CotizacionCrear(BaseModel):
    fecha: date
    tipo: str = Field(min_length=1, max_length=30)
    compra: Decimal | None = Field(default=None, gt=0)
    venta: Decimal = Field(gt=0)


class Cotizacion(CotizacionCrear):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fuente: str


# --- Reportes ---


class VentasMes(BaseModel):
    mes: str
    unidades: int
    ventas_ars: Decimal
    comisiones_ars: Decimal
    costo_ars: Decimal
    ganancia_ars: Decimal


class RentabilidadProducto(BaseModel):
    producto_id: int
    producto: str
    unidades: int
    ventas_ars: Decimal
    costo_ars: Decimal
    comisiones_ars: Decimal
    ganancia_ars: Decimal
    margen_sobre_ventas: Decimal


class VentasDia(BaseModel):
    fecha: date
    unidades: int
    operaciones: int
    ventas_ars: Decimal
    ganancia_ars: Decimal


class VentasTipo(BaseModel):
    tipo: TipoProducto
    unidades: int
    ventas_ars: Decimal
    ganancia_ars: Decimal
    margen_sobre_ventas: Decimal


class RentabilidadCanal(BaseModel):
    canal: Canal
    ventas: int
    unidades: int
    ventas_ars: Decimal
    comisiones_ars: Decimal
    costo_ars: Decimal
    ganancia_ars: Decimal
    margen_sobre_ventas: Decimal


class CostoPorLote(BaseModel):
    lote_id: int
    proveedor: str
    fecha_compra: date
    estado: EstadoLote
    tipo_cambio: Decimal
    desglose: Desglose


class StockValorizado(BaseModel):
    producto_id: int
    producto: str
    disponible: int
    costo_promedio_ars: Decimal
    valor_ars: Decimal
    stock_minimo: int
    reponer: bool
    vendidas_90_dias: int = 0
    dias_cobertura: int | None = None


class Resumen(BaseModel):
    mes: str
    ventas_mes_ars: Decimal
    ganancia_mes_ars: Decimal
    unidades_mes: int
    operaciones_mes: int
    ticket_promedio_ars: Decimal
    margen_mes: Decimal
    ventas_mes_anterior_ars: Decimal
    ganancia_mes_anterior_ars: Decimal
    unidades_mes_anterior: int
    variacion_ventas: Decimal | None
    variacion_ganancia: Decimal | None
    ventas_12_meses_ars: Decimal
    ganancia_12_meses_ars: Decimal
    margen_12_meses: Decimal
    stock_valorizado_ars: Decimal
    unidades_en_stock: int
    lotes_en_camino: int
    usd_en_camino: Decimal
    productos_a_reponer: int
    recargo_importacion: Decimal
    ultima_cotizacion: Cotizacion | None
