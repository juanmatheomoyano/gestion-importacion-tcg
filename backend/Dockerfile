FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CREAR_TABLAS=0
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY migraciones ./migraciones
COPY app ./app

# Usuario sin privilegios para correr la API.
RUN useradd --create-home api
USER api

EXPOSE 8000
# Aplica las migraciones pendientes y levanta la API. PORT lo define la plataforma de despliegue.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
