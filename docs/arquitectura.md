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
| Consultar rentabilidad | Ventas, costo de lo vendido, ganancia y margen. |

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
