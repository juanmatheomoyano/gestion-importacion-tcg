"""Comandos de consola.

    python -m app.cli crear-admin           crea un administrador (pide los datos)
    python -m app.cli demo                  carga datos de ejemplo para mostrar el sistema
"""
import argparse
import getpass
import sys
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select

from .config import CREAR_TABLAS
from .database import Base, SessionLocal, engine
from .models import (
    Canal,
    ComisionCanal,
    Cotizacion,
    EstadoLote,
    ItemLote,
    Lote,
    Producto,
    Rol,
    TipoProducto,
    Usuario,
    Venta,
)
from .services import canales
from .services.usuarios import crear_usuario


def crear_admin(_: argparse.Namespace) -> int:
    email = input("Email: ").strip()
    nombre = input("Nombre: ").strip() or "Administrador"
    clave = getpass.getpass("Clave (mínimo 8 caracteres): ")
    if clave != getpass.getpass("Repetir clave: "):
        print("Las claves no coinciden.")
        return 1
    with SessionLocal() as db:
        if db.scalar(select(Usuario).where(func.lower(Usuario.email) == email.lower())):
            print("Ya existe un usuario con ese email.")
            return 1
        try:
            crear_usuario(db, email, nombre, clave, Rol.admin)
        except ValueError as exc:
            print(exc)
            return 1
    print(f"Administrador {email} creado.")
    return 0


PRODUCTOS_DEMO = [
    ("Caja Aura Seeker (JP)", TipoProducto.sellado, "JP", "Aura Seeker", 4),
    ("Caja Terastal Festival ex (JP)", TipoProducto.sellado, "JP", "Terastal Festival ex", 2),
    ("Elite Trainer Box Surging Sparks", TipoProducto.sellado, "EN", "Surging Sparks", 1),
    ("Pikachu ex 238/191", TipoProducto.carta, "EN", "Surging Sparks", 0),
    ("Umbreon ex SAR", TipoProducto.carta, "JP", "Terastal Festival ex", 0),
]


def cargar_demo(_: argparse.Namespace) -> int:
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Producto)):
            print("La base ya tiene productos; la demo solo se carga en una base vacía.")
            return 1
        productos = [
            Producto(nombre=n, tipo=t, idioma=i, expansion=e, stock_minimo=m)
            for n, t, i, e, m in PRODUCTOS_DEMO
        ]
        db.add_all(productos)
        db.flush()
        aura, terastal, etb, pikachu, umbreon = productos

        hoy = date.today()
        lote1 = Lote(
            proveedor="Tienda en Tokio",
            fecha_compra=hoy - timedelta(days=75),
            estado=EstadoLote.recibido,
            tipo_cambio=Decimal("1180"),
            costo_envio_usd=Decimal("85"),
            impuestos_ars=Decimal("210000"),
            items=[
                ItemLote(producto_id=aura.id, cantidad=6, precio_unitario_usd=Decimal("52")),
                ItemLote(producto_id=terastal.id, cantidad=4, precio_unitario_usd=Decimal("61")),
                ItemLote(producto_id=umbreon.id, cantidad=1, precio_unitario_usd=Decimal("390")),
            ],
        )
        lote2 = Lote(
            proveedor="Distribuidor en Miami",
            fecha_compra=hoy - timedelta(days=40),
            estado=EstadoLote.recibido,
            tipo_cambio=Decimal("1215"),
            costo_envio_usd=Decimal("60"),
            impuestos_ars=Decimal("150000"),
            otros_gastos_ars=Decimal("12000"),
            items=[
                ItemLote(producto_id=etb.id, cantidad=5, precio_unitario_usd=Decimal("48")),
                ItemLote(producto_id=pikachu.id, cantidad=3, precio_unitario_usd=Decimal("95")),
            ],
        )
        lote3 = Lote(
            proveedor="Tienda en Tokio",
            fecha_compra=hoy - timedelta(days=8),
            estado=EstadoLote.en_transito,
            tipo_cambio=Decimal("1240"),
            costo_envio_usd=Decimal("70"),
            items=[ItemLote(producto_id=aura.id, cantidad=8, precio_unitario_usd=Decimal("50"))],
        )
        db.add_all([lote1, lote2, lote3])

        db.add_all(
            [
                ComisionCanal(canal=Canal.marketplace, comision=Decimal("0.14"), costo_fijo_ars=Decimal("1500")),
                ComisionCanal(canal=Canal.web, comision=Decimal("0.05"), costo_fijo_ars=Decimal("0")),
                ComisionCanal(canal=Canal.presencial, comision=Decimal("0"), costo_fijo_ars=Decimal("0")),
            ]
        )
        db.add_all(
            [
                Cotizacion(fecha=hoy, tipo="oficial", compra=Decimal("1180"), venta=Decimal("1220"), fuente="demo"),
                Cotizacion(fecha=hoy, tipo="tarjeta", compra=None, venta=Decimal("1586"), fuente="demo"),
            ]
        )
        db.flush()

        ventas = [
            (aura, 2, "135000", Canal.presencial, 60),
            (terastal, 1, "150000", Canal.marketplace, 55),
            (aura, 1, "139000", Canal.web, 35),
            (etb, 2, "110000", Canal.marketplace, 30),
            (pikachu, 1, "190000", Canal.web, 20),
            (terastal, 2, "148000", Canal.presencial, 12),
            (aura, 2, "140000", Canal.marketplace, 3),
        ]
        for producto, cantidad, precio, canal, dias in ventas:
            config = canales.obtener(db, canal)
            total = Decimal(precio) * cantidad
            db.add(
                Venta(
                    producto_id=producto.id,
                    fecha=hoy - timedelta(days=dias),
                    cantidad=cantidad,
                    precio_unitario_ars=Decimal(precio),
                    canal=canal,
                    comision_ars=canales.comision_de_venta(total, config.comision, config.costo_fijo_ars),
                )
            )
        db.commit()
    print("Datos de ejemplo cargados: 5 productos, 3 lotes, 7 ventas, comisiones y cotizaciones.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("crear-admin", help="Crea un usuario administrador").set_defaults(func=crear_admin)
    sub.add_parser("demo", help="Carga datos de ejemplo en una base vacía").set_defaults(func=cargar_demo)
    args = parser.parse_args(argv)
    if CREAR_TABLAS:
        Base.metadata.create_all(bind=engine)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
