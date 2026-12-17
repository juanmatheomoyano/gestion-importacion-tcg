"""Claves y tokens de acceso.

Las claves se guardan con PBKDF2-SHA256 y sal aleatoria (biblioteca estándar de Python).
El acceso a la API se hace con un token JWT firmado, que vence a las TOKEN_MINUTOS.
"""
import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from ..config import ITERACIONES_CLAVE, SECRET_KEY, TOKEN_MINUTOS

ALGORITMO = "HS256"
LARGO_MINIMO_CLAVE = 8


class TokenInvalido(Exception):
    pass


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode("ascii")


def hashear_clave(clave: str, iteraciones: int = ITERACIONES_CLAVE) -> str:
    """Devuelve 'pbkdf2_sha256$iteraciones$sal$hash'."""
    if len(clave) < LARGO_MINIMO_CLAVE:
        raise ValueError(f"La clave tiene que tener al menos {LARGO_MINIMO_CLAVE} caracteres")
    sal = secrets.token_bytes(16)
    derivada = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, iteraciones)
    return f"pbkdf2_sha256${iteraciones}${_b64(sal)}${_b64(derivada)}"


def verificar_clave(clave: str, guardada: str) -> bool:
    try:
        algoritmo, iteraciones, sal, esperado = guardada.split("$")
    except ValueError:
        return False
    if algoritmo != "pbkdf2_sha256":
        return False
    derivada = hashlib.pbkdf2_hmac(
        "sha256", clave.encode("utf-8"), base64.b64decode(sal), int(iteraciones)
    )
    # Comparación en tiempo constante para no filtrar información por demoras.
    return hmac.compare_digest(_b64(derivada), esperado)


def crear_token(usuario_id: int, rol: str, minutos: int = TOKEN_MINUTOS) -> str:
    ahora = datetime.now(timezone.utc)
    datos = {
        "sub": str(usuario_id),
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=minutos),
    }
    return jwt.encode(datos, SECRET_KEY, algorithm=ALGORITMO)


def leer_token(token: str) -> int:
    """Devuelve el id del usuario o lanza TokenInvalido."""
    try:
        datos = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITMO])
        return int(datos["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise TokenInvalido("Token inválido o vencido") from exc
