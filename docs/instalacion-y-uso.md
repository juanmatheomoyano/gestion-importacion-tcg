# Guía de instalación y uso

## Requisitos

- Python 3.11 o superior
- Node.js 20 o superior
- PostgreSQL 16 (o Docker para levantarlo con `docker compose`)

Para probar rápido sin PostgreSQL, el backend usa SQLite si no se define `DATABASE_URL`.

## Instalación

### 1. Base de datos

```bash
docker compose up -d
```

Crea una base `tcg` con usuario y contraseña `tcg` en el puerto 5432.

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Ajustar DATABASE_URL si hace falta
uvicorn app.main:app --reload
```

La API queda en http://localhost:8000 y la documentación interactiva en http://localhost:8000/docs.
Las tablas se crean solas al iniciar.

### 3. Frontend

```bash
cd frontend
npm install
cp .env.example .env             # VITE_API_URL=http://localhost:8000
npm run dev
```

La interfaz queda en http://localhost:5173.

## Uso

1. **Productos**: cargar un producto sellado o una carta a mano, o buscar una carta por nombre en el catálogo y tocar *Agregar*.
2. **Lotes y costos**: cargar un lote con proveedor, fecha, tipo de cambio, envío, impuestos y los productos con cantidad y precio en USD. Con *Ver costos* aparece el costo real de cada producto y el precio sugerido. El margen y la comisión del canal se pueden cambiar en la misma pantalla.
3. Cuando el lote llega, cambiar su estado a **Recibido**. Recién ahí suma stock.
4. **Stock, ventas y rentabilidad**: registrar ventas (no deja vender más de lo disponible) y ver ganancia y margen.

## Ejemplo

Lote de 4 cajas a USD 55 cada una, envío USD 40, impuestos ARS 60.000, tipo de cambio 1.200:

- Costo total: (220 + 40) x 1.200 + 60.000 = **ARS 372.000**
- Costo por caja: **ARS 93.000**
- Precio sugerido con 40 % de margen y 12 % de comisión: 93.000 x 1,40 / 0,88 = **ARS 147.954,55**
