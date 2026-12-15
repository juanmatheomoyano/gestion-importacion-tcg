# Pruebas

Se usan pruebas automatizadas con **pytest**. La base es SQLite en memoria y la API de catálogo se simula, así las pruebas no dependen de internet.

## Qué se prueba

| Archivo | Tipo | Qué verifica |
|---|---|---|
| `tests/test_costos.py` | Unitaria | Prorrateo de envío e impuestos, que la suma de costos coincida con lo pagado, lote sin valor, datos inválidos, precio sugerido con comisión, costo promedio de varios lotes. |
| `tests/test_catalogo.py` | Unitaria | Armado del filtro de búsqueda en la API pública y manejo de errores. |
| `tests/test_api.py` | Integración | Flujo completo: producto, lote, costos, stock solo con lote recibido, venta con y sin stock, rentabilidad; lote con producto inexistente; alta desde catálogo sin duplicar. |

## Cómo correrlas

```bash
cd backend
pytest -v
```

## Resultado (15/12/2026)

```

tests/test_api.py::test_flujo_completo_lote_costos_stock_venta PASSED    [  7%]
tests/test_api.py::test_lote_con_producto_inexistente PASSED             [ 15%]
tests/test_api.py::test_buscar_y_dar_de_alta_desde_catalogo PASSED       [ 23%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[pika-name:pika*] PASSED [ 30%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[charizard ex-name:"charizard ex"] PASSED [ 38%]
tests/test_catalogo.py::test_error_del_catalogo_se_informa PASSED        [ 46%]
tests/test_costos.py::test_prorratea_envio_e_impuestos_por_valor PASSED  [ 53%]
tests/test_costos.py::test_el_total_de_costos_coincide_con_lo_pagado PASSED [ 61%]
tests/test_costos.py::test_lote_sin_valor_reparte_por_unidades PASSED    [ 69%]
tests/test_costos.py::test_rechaza_datos_invalidos[items0-tc0] PASSED    [ 76%]
tests/test_costos.py::test_rechaza_datos_invalidos[items1-tc1] PASSED    [ 84%]
tests/test_costos.py::test_precio_sugerido_con_comision PASSED           [ 92%]
tests/test_costos.py::test_costo_promedio_de_varios_lotes PASSED         [100%]

============================== 13 passed in 0.16s ==============================
```

## Prueba manual de la API

Con el servidor levantado se cargó un producto y un lote de 4 cajas a USD 55, envío USD 40, impuestos ARS 60.000 y tipo de cambio 1.200. `GET /lotes/1/costos?margen=0.4&comision_canal=0.12` devolvió costo unitario ARS 93.000,00 y precio sugerido ARS 147.954,55, que coincide con el cálculo a mano.

## Pendiente

- Prueba contra la API real de Pokémon TCG en el entorno de despliegue.
- Pruebas de la interfaz.
