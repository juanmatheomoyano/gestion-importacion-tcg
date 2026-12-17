# Pruebas

Se usan pruebas automatizadas con **pytest**. La base es SQLite en memoria y las APIs externas (catálogo de Pokémon TCG y cotizaciones del dólar) se simulan, así las pruebas no dependen de internet. Cada prueba de la API arranca con un administrador y un vendedor de prueba y llama a los endpoints con su token, igual que la interfaz.

## Qué se prueba

| Archivo | Tipo | Qué verifica |
|---|---|---|
| `tests/test_costos.py` | Unitaria | Prorrateo de envío e impuestos, que la suma de costos coincida con lo pagado, lote sin valor, datos inválidos, precio sugerido con comisión, costo promedio de varios lotes. |
| `tests/test_catalogo.py` | Unitaria | Armado del filtro de búsqueda en la API pública y manejo de errores. |
| `tests/test_seguridad.py` | Unitaria | Hash de claves (formato, sal distinta, clave corta, hash mal formado) y tokens (ida y vuelta, vencido o alterado). |
| `tests/test_api.py` | Integración | Flujo completo: producto, lote, costos, stock solo con lote recibido, venta con y sin stock, rentabilidad; lote con producto inexistente; alta desde catálogo sin duplicar. |
| `tests/test_auth.py` | Integración | Inicio de sesión, rutas protegidas sin token, permisos por rol, alta y edición de usuarios, cambio de clave, que un administrador no pueda quitarse el rol a sí mismo. |
| `tests/test_canales_ventas.py` | Integración | Comisión por canal aplicada a la venta y al precio sugerido, venta anulada que devuelve el stock y sale de la rentabilidad, filtros de ventas por fecha y canal. |
| `tests/test_productos_lotes.py` | Integración | Edición, búsqueda y borrado de productos, transiciones de estado de un lote, borrado de lotes no recibidos. |
| `tests/test_cotizaciones.py` | Integración | Carga manual, última cotización, actualización desde la API simulada sin duplicar el día, respuestas inválidas y caída de la fuente externa. |
| `tests/test_reportes.py` | Integración | Tablero, ventas por mes, rentabilidad por producto, stock valorizado y exportación CSV. |
| `tests/test_migraciones.py` | Integración | Que las migraciones de Alembic generen exactamente el modelo de datos y que se puedan deshacer y volver a aplicar. |

## Cómo correrlas

```bash
cd backend
pytest -v
```

## Resultado (17/12/2026)

```
tests/test_api.py::test_flujo_completo_lote_costos_stock_venta PASSED    [  2%]
tests/test_api.py::test_lote_con_producto_inexistente PASSED             [  4%]
tests/test_api.py::test_buscar_y_dar_de_alta_desde_catalogo PASSED       [  6%]
tests/test_auth.py::test_sin_sesion_no_se_accede PASSED                  [  8%]
tests/test_auth.py::test_login_correcto_e_incorrecto PASSED              [ 10%]
tests/test_auth.py::test_token_falso_rechazado PASSED                    [ 12%]
tests/test_auth.py::test_yo_y_cambio_de_clave PASSED                     [ 14%]
tests/test_auth.py::test_vendedor_no_administra PASSED                   [ 16%]
tests/test_auth.py::test_admin_gestiona_usuarios PASSED                  [ 18%]
tests/test_auth.py::test_admin_no_se_quita_su_propio_acceso PASSED       [ 20%]
tests/test_canales_ventas.py::test_comisiones_por_canal_y_venta_neta PASSED [ 22%]
tests/test_canales_ventas.py::test_precio_sugerido_con_la_comision_del_canal PASSED [ 24%]
tests/test_canales_ventas.py::test_anular_venta_devuelve_el_stock PASSED [ 26%]
tests/test_canales_ventas.py::test_filtros_de_ventas PASSED              [ 28%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[pika-name:pika*] PASSED [ 30%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[charizard ex-name:"charizard ex"] PASSED [ 32%]
tests/test_catalogo.py::test_error_del_catalogo_se_informa PASSED        [ 34%]
tests/test_costos.py::test_prorratea_envio_e_impuestos_por_valor PASSED  [ 36%]
tests/test_costos.py::test_el_total_de_costos_coincide_con_lo_pagado PASSED [ 38%]
tests/test_costos.py::test_lote_sin_valor_reparte_por_unidades PASSED    [ 40%]
tests/test_costos.py::test_rechaza_datos_invalidos[items0-tc0] PASSED    [ 42%]
tests/test_costos.py::test_rechaza_datos_invalidos[items1-tc1] PASSED    [ 44%]
tests/test_costos.py::test_precio_sugerido_con_comision PASSED           [ 46%]
tests/test_costos.py::test_costo_promedio_de_varios_lotes PASSED         [ 48%]
tests/test_cotizaciones.py::test_traer_cotizaciones_de_la_api PASSED     [ 50%]
tests/test_cotizaciones.py::test_carga_manual_y_ultima PASSED            [ 52%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>0] PASSED [ 54%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>1] PASSED [ 56%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>2] PASSED [ 58%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>3] PASSED [ 60%]
tests/test_cotizaciones.py::test_api_caida_devuelve_502 PASSED           [ 62%]
tests/test_migraciones.py::test_upgrade_coincide_con_el_modelo PASSED    [ 64%]
tests/test_migraciones.py::test_downgrade_y_upgrade PASSED               [ 66%]
tests/test_productos_lotes.py::test_editar_buscar_y_borrar_productos PASSED [ 68%]
tests/test_productos_lotes.py::test_estados_del_lote PASSED              [ 70%]
tests/test_productos_lotes.py::test_borrar_lote_no_recibido PASSED       [ 72%]
tests/test_reportes.py::test_ventas_por_mes PASSED                       [ 74%]
tests/test_reportes.py::test_los_reportes_cierran_con_la_rentabilidad PASSED [ 76%]
tests/test_reportes.py::test_stock_valorizado_y_reposicion PASSED        [ 78%]
tests/test_reportes.py::test_resumen_del_tablero PASSED                  [ 80%]
tests/test_reportes.py::test_resumen_de_un_mes_puntual PASSED            [ 82%]
tests/test_reportes.py::test_exportar_ventas_csv PASSED                  [ 84%]
tests/test_seguridad.py::test_la_clave_se_guarda_con_sal_y_se_verifica PASSED [ 86%]
tests/test_seguridad.py::test_clave_corta_rechazada PASSED               [ 88%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[] PASSED        [ 90%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[texto-plano] PASSED [ 92%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[md5$1$a$b] PASSED [ 94%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[pbkdf2_sha256$x] PASSED [ 96%]
tests/test_seguridad.py::test_token_ida_y_vuelta PASSED                  [ 98%]
tests/test_seguridad.py::test_token_vencido_o_alterado PASSED            [100%]
============================== 50 passed in 3.15s ==============================
```

## Prueba manual de la API

Con el servidor levantado se cargó un producto y un lote de 4 cajas a USD 55, envío USD 40, impuestos ARS 60.000 y tipo de cambio 1.200. `GET /lotes/1/costos?margen=0.4&comision_canal=0.12` devolvió costo unitario ARS 93.000,00 y precio sugerido ARS 147.954,55, que coincide con el cálculo a mano.

El 17/12/2026 se levantó la API con una base SQLite nueva, se aplicaron las migraciones, se cargaron los datos de ejemplo con `python -m app.cli demo` y se verificó que el administrador se crea solo al iniciar, que el inicio de sesión devuelve un token y que `/reportes/resumen` y `/reportes/ventas-por-mes` devuelven los datos esperados.

## Pendiente

- Prueba contra las APIs reales de Pokémon TCG y de cotizaciones en el entorno de despliegue.
- Pruebas de la interfaz.
