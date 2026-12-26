"""Comandos de consola.

    python -m app.cli crear-admin           crea un administrador (pide los datos)
    python -m app.cli demo                  carga datos de ejemplo para mostrar el sistema
"""
import argparse
import getpass
import sys

from sqlalchemy import func, select

from .config import CREAR_TABLAS
from .database import Base, SessionLocal, engine
from .models import Producto, Rol, Usuario
from .services import demo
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


def cargar_demo(_: argparse.Namespace) -> int:
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Producto)):
            print("La base ya tiene productos; la demo solo se carga en una base vacía.")
            return 1
        cargado = demo.generar(db)
    print(
        f"Datos de ejemplo cargados: un año con {cargado['productos']} productos, "
        f"{cargado['lotes']} lotes y {cargado['ventas']} ventas, más comisiones y cotizaciones."
    )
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
