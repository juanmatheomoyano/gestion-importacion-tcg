# Despliegue en la nube

La materia recomienda que el sistema quede publicado. Este proyecto está preparado para
desplegarse en cualquier plataforma que ejecute contenedores Docker y ofrezca PostgreSQL
(por ejemplo Railway o Render). Los pasos de abajo usan Railway como ejemplo.

## Qué se despliega

| Servicio | Carpeta | Imagen | Puerto |
|---|---|---|---|
| Base de datos | (servicio administrado) | PostgreSQL 16 | 5432 |
| API | `backend/` | `backend/Dockerfile` | variable `PORT` |
| Interfaz | `frontend/` | `frontend/Dockerfile` (nginx) | 80 |

Al iniciar, el contenedor de la API corre `alembic upgrade head`, así que la base queda
siempre con el esquema al día antes de atender pedidos.

## Variables de entorno de la API

| Variable | Valor |
|---|---|
| `DATABASE_URL` | La URL de PostgreSQL que da la plataforma. Acepta `postgres://` o `postgresql://`. |
| `SECRET_KEY` | Un valor largo y aleatorio: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | La dirección pública de la interfaz, por ejemplo `https://gestion-tcg.up.railway.app` |
| `ADMIN_EMAIL` y `ADMIN_PASSWORD` | El primer administrador. Se crea solo si la base no tiene usuarios. |
| `CREAR_TABLAS` | `0` (ya viene así en el Dockerfile) |

## Variables de la interfaz

| Variable | Valor |
|---|---|
| `VITE_API_URL` | La dirección pública de la API. Se usa al compilar (argumento de build). |

## Pasos en Railway

1. Crear un proyecto nuevo y agregar una base **PostgreSQL**.
2. Agregar un servicio desde el repositorio de GitHub con *Root Directory* `backend`. Railway detecta el `Dockerfile`.
3. En ese servicio, cargar las variables de la API. En `DATABASE_URL` usar la referencia a la base del mismo proyecto.
4. Generar un dominio público para la API y comprobar `https://<dominio-api>/salud`.
5. Agregar otro servicio desde el mismo repositorio con *Root Directory* `frontend` y la variable `VITE_API_URL` con el dominio de la API.
6. Generar el dominio público de la interfaz y ponerlo en `CORS_ORIGINS` de la API.
7. Entrar con el administrador inicial y cambiar la clave desde *Configuración*.

## Probar todo en local con Docker

```bash
docker compose up --build
```

- Interfaz: http://localhost:8080
- API: http://localhost:8000/docs
- Usuario inicial: `admin@local.test` / `cambiar-esta-clave` (cambiar desde *Configuración*)

Para cargar datos de ejemplo en ese entorno:

```bash
docker compose exec api python -m app.cli demo
```

## Estado

Los archivos de despliegue están listos. La publicación en la nube requiere una cuenta del
alumno en la plataforma elegida y queda pendiente para antes de la defensa.
