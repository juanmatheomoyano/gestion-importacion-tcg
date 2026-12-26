# Arquitectura y diagramas UML

Los diagramas están en Mermaid, que GitHub muestra como imagen. También hay versiones en PNG en `docs/img/`.

![Arquitectura del sistema](img/arquitectura.png)

## Casos de uso

```mermaid
flowchart LR
    op((Operador))
    api[(API pública<br/>Pokémon TCG)]
    op --> CU1[Registrar producto]
    op --> CU2[Buscar carta en el catálogo]
    op --> CU3[Registrar lote de importación]
    op --> CU4[Cambiar estado del lote]
    op --> CU5[Ver costo real y precio sugerido]
    op --> CU6[Registrar venta]
    op --> CU7[Consultar stock]
    op --> CU8[Consultar rentabilidad]
    op --> CU9[Simular una compra]
    CU2 --> api
    CU2 -. extiende .-> CU1
    CU6 -. incluye .-> CU7
```

| Caso de uso | Descripción |
|---|---|
| Registrar producto | Alta manual de una carta suelta o un producto sellado. |
| Buscar carta en el catálogo | Busca por nombre en la API pública y da de alta la carta con su expansión e imagen. |
| Registrar lote de importación | Proveedor, fecha, tipo de cambio, envío, impuestos, gastos y los productos con cantidad y precio en USD. |
| Cambiar estado del lote | Pedido, en tránsito o recibido. Solo los recibidos suman stock. |
| Ver costo real y precio sugerido | Prorratea gastos por ítem y calcula el precio según margen y comisión. |
| Registrar venta | Descuenta stock. Rechaza la venta si no hay disponible. |
| Consultar stock | Ingresado, vendido, disponible y costo promedio por producto. |
| Consultar rentabilidad | Ventas, costo de lo vendido, ganancia y margen, por producto y por canal. |
| Simular una compra | Antes de comprar: costo puesto por unidad, precio mínimo para no perder y precio sugerido. |

## Diagrama de clases (modelo de datos)

![Modelo de datos](img/modelo-datos.png)

```mermaid
classDiagram
    class Producto {
        +int id
        +str nombre
        +TipoProducto tipo
        +str idioma
        +str expansion
        +str id_catalogo
        +str imagen_url
    }
    class Lote {
        +int id
        +str proveedor
        +date fecha_compra
        +EstadoLote estado
        +Decimal tipo_cambio
        +Decimal costo_envio_usd
        +Decimal impuestos_ars
        +Decimal otros_gastos_ars
    }
    class ItemLote {
        +int id
        +int cantidad
        +Decimal precio_unitario_usd
    }
    class Venta {
        +int id
        +date fecha
        +int cantidad
        +Decimal precio_unitario_ars
        +Canal canal
    }
    class TipoProducto {
        <<enumeration>>
        carta
        sellado
    }
    class EstadoLote {
        <<enumeration>>
        pedido
        en_transito
        recibido
    }
    class Canal {
        <<enumeration>>
        web
        marketplace
        presencial
    }
    Lote "1" *-- "1..*" ItemLote
    Producto "1" -- "0..*" ItemLote
    Producto "1" -- "0..*" Venta
```

## Secuencia: ver el costo real de un lote

```mermaid
sequenceDiagram
    actor Op as Operador
    participant UI as React
    participant API as FastAPI /lotes/{id}/costos
    participant DB as PostgreSQL
    participant C as costos.py
    Op->>UI: Elige un lote y un margen
    UI->>API: GET /lotes/1/costos?margen=0.40&comision_canal=0.12
    API->>DB: Lote con sus ítems y productos
    DB-->>API: Datos del lote
    API->>C: calcular_costos(items, gastos)
    C-->>API: Costo por ítem
    API->>C: precio_sugerido(costo unitario, margen, comisión)
    C-->>API: Precio sugerido
    API-->>UI: JSON con costos y precios
    UI-->>Op: Tabla con costo unitario y precio sugerido
```

## Decisiones de diseño

- **Montos con `Decimal`** y columnas `NUMERIC`, para no perder centavos por usar punto flotante.
- **Lógica de costos separada** de la API y de la base: se prueba sola y se puede reutilizar.
- **El stock se calcula**, no se guarda: sale de los lotes recibidos menos las ventas, así no se desincroniza.
- **Costo promedio ponderado** para la rentabilidad, porque un mismo producto puede llegar en lotes con costos distintos.

## Módulos agregados en diciembre (segunda etapa)

| Módulo | Qué hace |
|---|---|
| `services/seguridad.py`, `auth.py`, `routers/auth.py` | Claves con PBKDF2-SHA256 y sal, tokens JWT firmados, roles administrador y vendedor. Todas las rutas salvo el inicio de sesión piden token. |
| `services/canales.py`, `routers/canales.py` | Comisión porcentual y costo fijo por canal. La comisión de cada venta se guarda al registrarla, para que un cambio posterior no altere ventas pasadas. |
| `services/cotizaciones.py`, `routers/cotizaciones.py` | Tipos de cambio cargados a mano o traídos de una API pública, uno por tipo y día. |
| `services/reportes.py`, `routers/reportes.py` | Tablero, ventas por mes, rentabilidad por producto y por canal, costo puesto por lote, stock valorizado y exportación CSV. |
| `services/simulador.py`, `routers/simulador.py` | Costo puesto y precio sugerido de una compra que todavía no se hizo, con las mismas reglas que un lote real. No guarda nada. |
| `migraciones/` | Migraciones de Alembic; una prueba verifica que coincidan con los modelos. |
| `cli.py` | Comandos para crear un administrador y cargar datos de ejemplo. |

Nuevas clases del modelo:

```mermaid
classDiagram
    class Usuario {
        +int id
        +str email
        +str nombre
        +Rol rol
        +bool activo
    }
    class ComisionCanal {
        +Canal canal
        +Decimal comision
        +Decimal costo_fijo_ars
    }
    class Cotizacion {
        +int id
        +date fecha
        +str tipo
        +Decimal compra
        +Decimal venta
        +str fuente
    }
    class Venta {
        +Decimal comision_ars
        +bool anulada
    }
    Usuario "1" -- "0..*" Venta : registra
    ComisionCanal ..> Venta : calcula comisión
```
