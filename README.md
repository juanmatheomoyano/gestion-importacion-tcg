# Sistema de gestión de importación y reventa de cartas coleccionables (TCG)

Proyecto de **Prácticas de Laboratorio**, Tecnicatura en Programación de Computadoras, Universidad de Belgrano.
Alumno: Juan Matheo Moyano. Docente tutor: Mg. Ing. Guillermo Ramiro Maquieira. Defensa: 11/02/2027.

## Qué resuelve

Un emprendimiento que importa producto de Pokémon TCG para revender en Argentina compra en dólares, paga envío internacional, impuestos de aduana y convierte a pesos con un tipo de cambio que cambia mes a mes. El sistema calcula el **costo real de cada producto** de un lote, sugiere el **precio de venta** según margen y comisión del canal, y lleva **stock, ventas y rentabilidad**.

## Estado del avance (26/12/2026)

| Módulo | Estado |
|---|---|
| Modelo de datos (productos, lotes, ítems, ventas, usuarios, canales, cotizaciones) | Hecho |
| Cálculo de costo real por producto y precio sugerido | Hecho, con pruebas |
| API REST de productos, lotes, costos, stock, ventas y rentabilidad | Hecho, con pruebas |
| Integración con el catálogo público de Pokémon TCG | Hecho, probado con la API simulada (la API real no respondía el 26/12/2026) |
| Inicio de sesión con roles (administrador y vendedor) | Hecho, con pruebas |
| Comisión configurable por canal de venta y anulación de ventas | Hecho, con pruebas |
| Cotizaciones del dólar (carga manual y consulta a una API pública) | Hecho; formato verificado contra la API real el 26/12/2026 |
| Reportes (tablero, ventas por mes, rentabilidad por producto y por canal, costo puesto por lote, stock valorizado, exportación CSV) | Hecho, con pruebas |
| Desglose del costo puesto (compra, envío, impuestos, otros) y recargo de importación | Hecho, con pruebas |
| Simulador de compra: costo puesto, precio mínimo y precio sugerido antes de comprar | Hecho, con pruebas |
| Interfaz web en React con tablero de estadística (indicadores, gráficos, reportes por período) | Hecho, con pruebas de pantalla |
| Datos de ejemplo de un año y versión de demostración sin servidor | Hecho |
| Migraciones con Alembic | Hecho, con pruebas |
| Contenedores Docker (base, API y web) | Hecho |
| Despliegue en la nube | Preparado; se publica desde la cuenta del alumno ([`docs/despliegue.md`](docs/despliegue.md)) |
| Demo grabada y presentación | Pendiente (febrero) |

## Entregables de la materia

Según los lineamientos del docente:

| Entregable | Dónde está | Estado |
|---|---|---|
| Ficha técnica (Word) | [`docs/ficha-propuesta-moyano.docx`](docs/ficha-propuesta-moyano.docx) ([PDF](docs/ficha-propuesta-moyano.pdf)) | Hecho |
| Presentación comercial y técnica | `docs/presentacion` | Pendiente (febrero) |
| Bitácora de avance | [`docs/bitacora.md`](docs/bitacora.md) | Al día |
| Herramientas utilizadas | [`docs/herramientas.md`](docs/herramientas.md) | Hecho |
| Diagramas UML | [`docs/arquitectura.md`](docs/arquitectura.md) | Hecho |
| Repositorio del código fuente | Este repositorio | Al día |
| README.md con documentación técnica | Este archivo | Hecho |
| Demo pregrabada | `docs/demo` | Pendiente (febrero) |
| Muestra en vivo del software funcional | Defensa del 11/02/2027 | Pendiente |

Tipo de desarrollo: **full stack** (React + FastAPI + PostgreSQL), que es el estándar que pide la materia. El sistema corre completo con Docker y está listo para publicarse en la nube.

## Arquitectura

![Arquitectura del sistema](docs/img/arquitectura.png)

```
React (Vite)  --HTTP/JSON-->  FastAPI  --SQLAlchemy-->  PostgreSQL
                                 |
                                 +--HTTP--> API pública Pokémon TCG
```

- `backend/app/services/costos.py`: lógica de costos como funciones puras, sin base de datos.
- `backend/app/services/inventario.py`: stock y rentabilidad a partir de lotes recibidos y ventas vigentes.
- `backend/app/services/reportes.py`: tablero, ventas por mes, rentabilidad por producto y por canal, costo por lote, stock valorizado y CSV.
- `backend/app/services/simulador.py`: costo puesto y precio de una compra que todavía no se hizo.
- `backend/app/services/seguridad.py`: claves con PBKDF2 y tokens JWT.
- `backend/app/services/canales.py` y `cotizaciones.py`: comisiones por canal y tipo de cambio.
- `backend/app/services/catalogo.py`: cliente de la API de Pokémon TCG.
- `backend/app/routers/`: endpoints REST, todos protegidos salvo el inicio de sesión.
- `backend/migraciones/`: migraciones de Alembic.
- `frontend/src/pages/`: pantallas de la interfaz.

Más detalle y diagramas UML en [`docs/arquitectura.md`](docs/arquitectura.md).

## Demostración sin servidor

La interfaz se puede compilar en modo demostración: no llama a la API y usa respuestas guardadas con un año de datos de ejemplo.

```bash
cd backend && python -m app.exportar_demo ../frontend/src/demo/datos.json   # regenera los datos
cd ../frontend && VITE_DEMO=1 npx vite build --outDir dist-demo --base ./
```

## Endpoints principales

| Recurso | Endpoints |
|---|---|
| Sesión y usuarios | `POST /auth/login`, `GET /auth/yo`, `POST /auth/cambiar-clave`, `GET/POST /usuarios`, `PATCH /usuarios/{id}` |
| Productos y catálogo | `GET/POST /productos`, `GET/PATCH/DELETE /productos/{id}`, `GET /catalogo/cartas` |
| Lotes | `GET/POST /lotes`, `GET /lotes/{id}`, `PATCH /lotes/{id}/estado`, `DELETE /lotes/{id}`, `GET /lotes/{id}/costos` (con desglose) |
| Simulador | `POST /simulador/importacion` |
| Ventas y stock | `GET/POST /ventas`, `PATCH /ventas/{id}/anular`, `GET /stock`, `GET /rentabilidad` |
| Canales | `GET /canales`, `PUT /canales/{canal}` |
| Cotizaciones | `GET/POST /cotizaciones`, `GET /cotizaciones/ultima`, `POST /cotizaciones/actualizar` |
| Reportes | `GET /reportes/resumen`, `/ventas-por-mes`, `/ventas-por-dia`, `/ventas-por-tipo`, `/rentabilidad-por-producto`, `/rentabilidad-por-canal`, `/costos-por-lote`, `/stock-valorizado`, `/ventas.csv` |

La documentación interactiva completa está en `http://localhost:8000/docs`.

## Regla de costos

Para cada ítem de un lote:

1. Proporción = valor de compra del ítem (USD) / valor de compra total del lote (USD).
2. Envío del ítem (USD) = envío del lote x proporción.
3. Gastos del ítem (ARS) = (impuestos + otros gastos del lote) x proporción.
4. Costo total (ARS) = (valor de compra + envío del ítem) x tipo de cambio + gastos del ítem.
5. Costo unitario = costo total / cantidad.
6. Precio sugerido = (costo unitario x (1 + margen) + costo fijo del canal) / (1 - comisión del canal). Con margen 0 da el precio mínimo para no perder.
7. Comisión de una venta = total de la venta x comisión del canal + costo fijo del canal.

Recargo de importación = (costo puesto total - compra en pesos) / compra en pesos: cuánto se agrega por traerlo.

El stock solo cuenta lotes en estado **recibido**. La rentabilidad usa el **costo promedio ponderado** de cada producto, descuenta comisiones y no cuenta ventas anuladas.

## Instalación y uso

Ver [`docs/instalacion-y-uso.md`](docs/instalacion-y-uso.md). Resumen:

```bash
# Todo con Docker (base, API y web en http://localhost:8080)
docker compose up --build

# O por partes, para desarrollo
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # definir ADMIN_EMAIL y ADMIN_PASSWORD
alembic upgrade head
python -m app.cli demo             # opcional: datos de ejemplo
uvicorn app.main:app --reload      # http://localhost:8000/docs

cd ../frontend
npm install
npm run dev                        # http://localhost:5173
```

## Pruebas

```bash
cd backend && pytest -v      # 73 pruebas de la API y la lógica
cd frontend && npm test      # 10 pruebas de pantallas
```

Resultados documentados en [`docs/pruebas.md`](docs/pruebas.md).

## Documentación

- [Ficha de propuesta](docs/ficha-propuesta-moyano.docx)
- [Arquitectura y diagramas UML](docs/arquitectura.md)
- [Instalación y uso](docs/instalacion-y-uso.md)
- [Despliegue](docs/despliegue.md)
- [Pruebas](docs/pruebas.md)
- [Bitácora de avance](docs/bitacora.md)
- [Herramientas utilizadas](docs/herramientas.md)

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
