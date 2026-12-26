# Guía de instalación y uso

## Requisitos

- Python 3.11 o superior
- Node.js 20 o superior
- PostgreSQL 16, o Docker para levantar todo con `docker compose`

Para probar rápido sin PostgreSQL, el backend usa SQLite si no se define `DATABASE_URL`.

## Opción 1: todo con Docker

```bash
docker compose up --build
```

Levanta tres contenedores:

| Servicio | Dirección | Qué es |
|---|---|---|
| `db` | puerto 5432 | PostgreSQL 16 con la base `tcg` |
| `api` | http://localhost:8000/docs | FastAPI; aplica las migraciones al iniciar |
| `web` | http://localhost:8080 | Interfaz React servida con nginx |

El primer administrador se crea solo con `ADMIN_EMAIL` y `ADMIN_PASSWORD`. Si no se definen, en local se usa `admin@local.test` con la clave `cambiar-esta-clave`, que conviene cambiar desde *Configuración* al entrar.

## Opción 2: por partes (desarrollo)

### 1. Base de datos

```bash
docker compose up -d db
```

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Completar ADMIN_EMAIL, ADMIN_PASSWORD y SECRET_KEY
alembic upgrade head             # Crea o actualiza las tablas
uvicorn app.main:app --reload
```

La API queda en http://localhost:8000 y la documentación interactiva en http://localhost:8000/docs.

Comandos útiles:

```bash
python -m app.cli crear-admin    # Crea un administrador pidiendo email, nombre y clave
python -m app.cli demo           # Carga un año de datos de ejemplo (solo en una base vacía)
alembic revision --autogenerate -m "descripcion"   # Nueva migración tras cambiar los modelos
```

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env             # VITE_API_URL=http://localhost:8000
npm run dev
npm test                         # pruebas de pantallas
```

La interfaz queda en http://localhost:5173.

### Datos de ejemplo con Docker

```bash
docker compose exec api python -m app.cli demo
```

La demo se carga solo si la base no tiene productos. Para empezar de cero con los datos de ejemplo nuevos, `docker compose down -v` borra la base de Docker (se pierde todo lo cargado en ella) y `docker compose up --build` la vuelve a crear.

## Variables de entorno del backend

| Variable | Para qué sirve |
|---|---|
| `DATABASE_URL` | Base de datos. Acepta `postgres://` y `postgresql://` y los adapta al driver. |
| `SECRET_KEY` | Firma de los tokens de sesión. En producción, un valor largo y aleatorio. |
| `TOKEN_MINUTOS` | Duración de la sesión (480 por defecto). |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NOMBRE` | Primer administrador, si la base no tiene usuarios. |
| `CREAR_TABLAS` | `1` crea las tablas al iniciar (desarrollo); `0` deja todo a Alembic. |
| `CORS_ORIGINS` | Direcciones de la interfaz que pueden usar la API, separadas por coma. |
| `DOLAR_API_URL` | Fuente pública de cotizaciones del dólar. |
| `POKEMONTCG_API_KEY` | Clave opcional del catálogo de Pokémon TCG. |

## Uso

1. **Iniciar sesión** con el administrador. Hay dos roles: *administrador* (todo) y *vendedor* (carga y consulta, sin borrar ni anular ni cambiar configuración).
2. **Tablero**: ocho indicadores con variación contra el mes anterior, ventas y ganancia de 12 meses, ventas por día, dólar de 45 días, ganancia por canal, por tipo y por producto, y el stock que hay que atender (sin stock, bajo el mínimo o con menos de 30 días de cobertura).
3. **Simulador**: antes de comprar, cargar los productos con su precio en USD, el envío y los impuestos (en porcentaje sobre compra más envío, o en pesos si ya se conocen). Muestra el costo puesto por unidad, el precio mínimo para no perder y el precio sugerido según el margen y el canal. Si no se escribe el tipo de cambio, usa la última cotización del tipo elegido (por defecto, dólar tarjeta). No guarda nada.
4. **Productos**: cargar un producto sellado o una carta a mano, o buscar una carta en el catálogo y tocar *Agregar*. Cada producto tiene un stock mínimo que dispara el aviso de reposición.
5. **Lotes y costos**: cargar un lote con proveedor, fecha, tipo de cambio, envío, impuestos y los productos con cantidad y precio en USD. El botón *Usar* toma la última cotización cargada. *Ver costos* muestra el costo real de cada producto, el precio sugerido según el margen y el canal elegido, y de qué está hecho el costo (compra, envío, impuestos y otros gastos).
6. Cuando el lote llega, cambiar su estado a **Recibido**. Recién ahí suma stock, y ya no se puede volver atrás ni borrar.
7. **Stock y ventas**: registrar ventas (no deja vender más de lo disponible). La comisión del canal se calcula sola. Un administrador puede anular una venta: deja de contar en stock y rentabilidad, pero queda registrada.
8. **Reportes**: filtrar por fechas, ver ventas por mes, rentabilidad por producto y por canal, costo puesto por lote y stock valorizado, y exportar las ventas a CSV para Excel.
9. **Cotizaciones**: cargar una cotización a mano o tocar *Actualizar* para traer las del día desde la API pública.
10. **Configuración**: comisión y costo fijo de cada canal, usuarios (solo administrador) y cambio de clave.

## Ejemplo

Lote de 4 cajas a USD 55 cada una, envío USD 40, impuestos ARS 60.000, tipo de cambio 1.200:

- Costo total: (220 + 40) x 1.200 + 60.000 = **ARS 372.000**
- Costo por caja: **ARS 93.000**
- Precio sugerido con 40 % de margen y 12 % de comisión: 93.000 x 1,40 / 0,88 = **ARS 147.954,55**
- En el simulador, el precio mínimo para no perder vendiendo sin comisión es ARS 93.000 y el recargo de importación es 40,9 % ((372.000 - 264.000) / 264.000).
- Si se vende una caja a ARS 150.000 por un canal con 12 % de comisión y ARS 500 de costo fijo, la comisión es 150.000 x 0,12 + 500 = **ARS 18.500**.
