"""Alta del primer administrador.

Si la base no tiene usuarios y están definidas ADMIN_EMAIL y ADMIN_PASSWORD,
se crea ese administrador al iniciar. También se puede crear desde la consola:
    python -m app.cli crear-admin
"""
import logging

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..config import ADMIN_EMAIL, ADMIN_NOMBRE, ADMIN_PASSWORD
from ..models import Rol, Usuario
from .seguridad import hashear_clave

log = logging.getLogger(__name__)


def crear_usuario(db: Session, email: str, nombre: str, clave: str, rol: Rol) -> Usuario:
    usuario = Usuario(email=email.lower(), nombre=nombre, rol=rol, clave_hash=hashear_clave(clave))
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def crear_admin_inicial(db: Session) -> Usuario | None:
    if not (ADMIN_EMAIL and ADMIN_PASSWORD):
        return None
    try:
        hay = db.scalar(select(func.count()).select_from(Usuario))
    except SQLAlchemyError:
        # La tabla todavía no existe (por ejemplo, falta correr las migraciones).
        log.warning("No se pudo revisar la tabla de usuarios; ¿faltan las migraciones?")
        db.rollback()
        return None
    if hay:
        return None
    log.info("Creando el administrador inicial %s", ADMIN_EMAIL)
    return crear_usuario(db, ADMIN_EMAIL, ADMIN_NOMBRE, ADMIN_PASSWORD, Rol.admin)
