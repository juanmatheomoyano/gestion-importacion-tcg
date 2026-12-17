"""Dependencias de FastAPI para exigir un usuario logueado o un administrador."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import models
from .database import get_db
from .services.seguridad import TokenInvalido, leer_token

esquema = HTTPBearer(auto_error=False, description="Token obtenido en POST /auth/login")


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema),
    db: Session = Depends(get_db),
) -> models.Usuario:
    no_autorizado = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Hace falta iniciar sesión",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credenciales is None:
        raise no_autorizado
    try:
        usuario_id = leer_token(credenciales.credentials)
    except TokenInvalido as exc:
        raise no_autorizado from exc
    usuario = db.get(models.Usuario, usuario_id)
    if usuario is None or not usuario.activo:
        raise no_autorizado
    return usuario


def solo_admin(usuario: models.Usuario = Depends(usuario_actual)) -> models.Usuario:
    if usuario.rol != models.Rol.admin:
        raise HTTPException(status_code=403, detail="Solo un administrador puede hacer esto")
    return usuario
