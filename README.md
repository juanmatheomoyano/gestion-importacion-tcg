# Sistema de gestión de importación y reventa de cartas coleccionables (TCG)

Proyecto de **Prácticas de Laboratorio**, Tecnicatura en Programación de Computadoras, Universidad de Belgrano.
Alumno: Juan Matheo Moyano. Docente tutor: Mg. Ing. Guillermo Ramiro Maquieira. Defensa: 11/02/2027.

## Qué resuelve

Un emprendimiento que importa producto de Pokémon TCG para revender en Argentina compra en dólares, paga envío internacional, impuestos de aduana y convierte a pesos con un tipo de cambio que cambia mes a mes. El sistema calcula el **costo real de cada producto** de un lote, sugiere el **precio de venta** según margen y comisión del canal, y lleva **stock, ventas y rentabilidad**.

## Estado del avance (diciembre 2026)

| Módulo | Estado |
|---|---|
| Modelo de datos (productos, lotes, ítems, ventas) | Hecho |
| Cálculo de costo real por producto y precio sugerido | Hecho, con pruebas |
| API REST de productos, lotes, costos, stock, ventas y rentabilidad | Hecho, con pruebas |
| Integración con el catálogo público de Pokémon TCG | Hecho, probado con la API simulada |
| Interfaz web en React (productos, lotes y costos, stock y ventas) | Primera versión |
| Migraciones con Alembic | Pendiente (enero) |
| Despliegue en la nube | Pendiente (enero) |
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

Tipo de desarrollo: **full stack** (React + FastAPI + PostgreSQL), que es el estándar que pide la materia. El despliegue en la nube está previsto para enero.

## Arquitectura

![Arquitectura del sistema](docs/img/arquitectura.png)

```
React (Vite)  --HTTP/JSON-->  FastAPI  --SQLAlchemy-->  PostgreSQL
                                 |
                                 +--HTTP--> API pública Pokémon TCG
```

- `backend/app/services/costos.py`: lógica de costos como funciones puras, sin base de datos.
- `backend/app/services/inventario.py`: stock y rentabilidad a partir de lotes recibidos y ventas.
- `backend/app/services/catalogo.py`: cliente de la API de Pokémon TCG.
- `backend/app/routers/`: endpoints REST.
- `frontend/src/pages/`: pantallas de la interfaz.

Más detalle y diagramas UML en [`docs/arquitectura.md`](docs/arquitectura.md).

## Regla de costos

Para cada ítem de un lote:

1. Proporción = valor de compra del ítem (USD) / valor de compra total del lote (USD).
2. Envío del ítem (USD) = envío del lote x proporción.
3. Gastos del ítem (ARS) = (impuestos + otros gastos del lote) x proporción.
4. Costo total (ARS) = (valor de compra + envío del ítem) x tipo de cambio + gastos del ítem.
5. Costo unitario = costo total / cantidad.
6. Precio sugerido = costo unitario x (1 + margen) / (1 - comisión del canal).

El stock solo cuenta lotes en estado **recibido**. La rentabilidad usa el **costo promedio ponderado** de cada producto.

## Instalación y uso

Ver [`docs/instalacion-y-uso.md`](docs/instalacion-y-uso.md). Resumen:

```bash
# Base de datos
docker compose up -d

# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload      # http://localhost:8000/docs

# Frontend
cd ../frontend
npm install
npm run dev                        # http://localhost:5173
```

## Pruebas

```bash
cd backend && pytest -v
```

Resultados documentados en [`docs/pruebas.md`](docs/pruebas.md).

## Documentación

- [Ficha de propuesta](docs/ficha-propuesta-moyano.docx)
- [Arquitectura y diagramas UML](docs/arquitectura.md)
- [Instalación y uso](docs/instalacion-y-uso.md)
- [Pruebas](docs/pruebas.md)
- [Bitácora de avance](docs/bitacora.md)
- [Herramientas utilizadas](docs/herramientas.md)

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
