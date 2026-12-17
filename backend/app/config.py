"""Configuración leída de variables de entorno, con valores por defecto para desarrollo."""
import os


def _lista(valor: str) -> list[str]:
    return [v.strip() for v in valor.split(",") if v.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tcg.db")
# Algunos proveedores entregan la URL como postgres:// y SQLAlchemy necesita el nombre del driver.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

POKEMONTCG_API_URL = os.getenv("POKEMONTCG_API_URL", "https://api.pokemontcg.io/v2")
POKEMONTCG_API_KEY = os.getenv("POKEMONTCG_API_KEY", "")
DOLAR_API_URL = os.getenv("DOLAR_API_URL", "https://dolarapi.com/v1")

# En desarrollo las tablas se crean solas. En producción se usa "alembic upgrade head".
CREAR_TABLAS = os.getenv("CREAR_TABLAS", "1") == "1"

CORS_ORIGINS = _lista(os.getenv("CORS_ORIGINS", "http://localhost:5173"))

# Autenticación
SECRET_KEY = os.getenv("SECRET_KEY", "solo-para-desarrollo-cambiar-en-produccion")
TOKEN_MINUTOS = int(os.getenv("TOKEN_MINUTOS", "480"))
ITERACIONES_CLAVE = int(os.getenv("ITERACIONES_CLAVE", "240000"))
# Si no hay usuarios, al iniciar se crea este administrador.
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_NOMBRE = os.getenv("ADMIN_NOMBRE", "Administrador")
