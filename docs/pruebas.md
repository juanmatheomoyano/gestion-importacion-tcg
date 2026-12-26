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
| `tests/test_importacion.py` | Unitaria e integración | Desglose del costo puesto y recargo de importación, precio con costo fijo del canal, formato real de la API del dólar (respuesta guardada del 24/12/2026), fecha de la cotización en hora de Argentina, simulador de compra (coincide con un lote real, impuestos en porcentaje, canal, última cotización, validaciones), rentabilidad por canal y costo por lote. |
| `tests/test_tablero.py` | Integración | Variación contra el mes anterior, ticket promedio, margen, ventana de 12 meses, ventas por día con días en cero, ventas por tipo, días de cobertura de stock, y que los datos de ejemplo sean coherentes (nunca venden más de lo que entró) y reproducibles. |
| `tests/test_migraciones.py` | Integración | Que las migraciones de Alembic generen exactamente el modelo de datos y que se puedan deshacer y volver a aplicar. |

## Cómo correrlas

```bash
cd backend
pytest -v
```

## Resultado del backend (26/12/2026)

```
tests/test_api.py::test_flujo_completo_lote_costos_stock_venta PASSED    [  1%]
tests/test_api.py::test_lote_con_producto_inexistente PASSED             [  2%]
tests/test_api.py::test_buscar_y_dar_de_alta_desde_catalogo PASSED       [  4%]
tests/test_auth.py::test_sin_sesion_no_se_accede PASSED                  [  5%]
tests/test_auth.py::test_login_correcto_e_incorrecto PASSED              [  6%]
tests/test_auth.py::test_token_falso_rechazado PASSED                    [  8%]
tests/test_auth.py::test_yo_y_cambio_de_clave PASSED                     [  9%]
tests/test_auth.py::test_vendedor_no_administra PASSED                   [ 10%]
tests/test_auth.py::test_admin_gestiona_usuarios PASSED                  [ 12%]
tests/test_auth.py::test_admin_no_se_quita_su_propio_acceso PASSED       [ 13%]
tests/test_canales_ventas.py::test_comisiones_por_canal_y_venta_neta PASSED [ 15%]
tests/test_canales_ventas.py::test_precio_sugerido_con_la_comision_del_canal PASSED [ 16%]
tests/test_canales_ventas.py::test_anular_venta_devuelve_el_stock PASSED [ 17%]
tests/test_canales_ventas.py::test_filtros_de_ventas PASSED              [ 19%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[pika-name:pika*] PASSED [ 20%]
tests/test_catalogo.py::test_arma_el_filtro_de_busqueda[charizard ex-name:"charizard ex"] PASSED [ 21%]
tests/test_catalogo.py::test_error_del_catalogo_se_informa PASSED        [ 23%]
tests/test_costos.py::test_prorratea_envio_e_impuestos_por_valor PASSED  [ 24%]
tests/test_costos.py::test_el_total_de_costos_coincide_con_lo_pagado PASSED [ 26%]
tests/test_costos.py::test_lote_sin_valor_reparte_por_unidades PASSED    [ 27%]
tests/test_costos.py::test_rechaza_datos_invalidos[items0-tc0] PASSED    [ 28%]
tests/test_costos.py::test_rechaza_datos_invalidos[items1-tc1] PASSED    [ 30%]
tests/test_costos.py::test_precio_sugerido_con_comision PASSED           [ 31%]
tests/test_costos.py::test_costo_promedio_de_varios_lotes PASSED         [ 32%]
tests/test_cotizaciones.py::test_traer_cotizaciones_de_la_api PASSED     [ 34%]
tests/test_cotizaciones.py::test_carga_manual_y_ultima PASSED            [ 35%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>0] PASSED [ 36%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>1] PASSED [ 38%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>2] PASSED [ 39%]
tests/test_cotizaciones.py::test_errores_de_la_api_de_cotizaciones[<lambda>3] PASSED [ 41%]
tests/test_cotizaciones.py::test_api_caida_devuelve_502 PASSED           [ 42%]
tests/test_importacion.py::test_desglose_del_lote PASSED                 [ 43%]
tests/test_importacion.py::test_desglose_de_un_lote_gratis_no_divide_por_cero PASSED [ 45%]
tests/test_importacion.py::test_precio_sugerido_con_costo_fijo_del_canal PASSED [ 46%]
tests/test_importacion.py::test_formato_real_de_dolarapi PASSED          [ 47%]
tests/test_importacion.py::test_fecha_de_cotizacion_en_hora_argentina[2026-12-24T23:25:00.000Z-2026-12-24] PASSED [ 49%]
tests/test_importacion.py::test_fecha_de_cotizacion_en_hora_argentina[2026-12-25T01:30:00.000Z-2026-12-24] PASSED [ 50%]
tests/test_importacion.py::test_fecha_de_cotizacion_en_hora_argentina[2026-12-25T03:00:00.000Z-2026-12-25] PASSED [ 52%]
tests/test_importacion.py::test_fecha_de_cotizacion_en_hora_argentina[2026-12-25T10:00:00-2026-12-25] PASSED [ 53%]
tests/test_importacion.py::test_costos_del_lote_traen_desglose_y_costo_fijo_del_canal PASSED [ 54%]
tests/test_importacion.py::test_simulador_coincide_con_un_lote_real PASSED [ 56%]
tests/test_importacion.py::test_simulador_con_impuestos_en_porcentaje_y_canal PASSED [ 57%]
tests/test_importacion.py::test_simulador_usa_la_ultima_cotizacion PASSED [ 58%]
tests/test_importacion.py::test_simulador_valida_los_datos PASSED        [ 60%]
tests/test_importacion.py::test_el_simulador_pide_sesion PASSED          [ 61%]
tests/test_importacion.py::test_rentabilidad_por_canal PASSED            [ 63%]
tests/test_importacion.py::test_costos_por_lote_y_recargo_en_el_tablero PASSED [ 64%]
tests/test_migraciones.py::test_upgrade_coincide_con_el_modelo PASSED    [ 65%]
tests/test_migraciones.py::test_downgrade_y_upgrade PASSED               [ 67%]
tests/test_productos_lotes.py::test_editar_buscar_y_borrar_productos PASSED [ 68%]
tests/test_productos_lotes.py::test_estados_del_lote PASSED              [ 69%]
tests/test_productos_lotes.py::test_borrar_lote_no_recibido PASSED       [ 71%]
tests/test_reportes.py::test_ventas_por_mes PASSED                       [ 72%]
tests/test_reportes.py::test_los_reportes_cierran_con_la_rentabilidad PASSED [ 73%]
tests/test_reportes.py::test_stock_valorizado_y_reposicion PASSED        [ 75%]
tests/test_reportes.py::test_resumen_del_tablero PASSED                  [ 76%]
tests/test_reportes.py::test_resumen_de_un_mes_puntual PASSED            [ 78%]
tests/test_reportes.py::test_exportar_ventas_csv PASSED                  [ 79%]
tests/test_seguridad.py::test_la_clave_se_guarda_con_sal_y_se_verifica PASSED [ 80%]
tests/test_seguridad.py::test_clave_corta_rechazada PASSED               [ 82%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[] PASSED        [ 83%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[texto-plano] PASSED [ 84%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[md5$1$a$b] PASSED [ 86%]
tests/test_seguridad.py::test_hash_mal_formado_no_valida[pbkdf2_sha256$x] PASSED [ 87%]
tests/test_seguridad.py::test_token_ida_y_vuelta PASSED                  [ 89%]
tests/test_seguridad.py::test_token_vencido_o_alterado PASSED            [ 90%]
tests/test_tablero.py::test_resumen_compara_con_el_mes_anterior PASSED   [ 91%]
tests/test_tablero.py::test_resumen_sin_mes_anterior_no_inventa_variacion PASSED [ 93%]
tests/test_tablero.py::test_ventas_por_dia_completa_los_dias_sin_ventas PASSED [ 94%]
tests/test_tablero.py::test_ventas_por_tipo PASSED                       [ 95%]
tests/test_tablero.py::test_cobertura_de_stock PASSED                    [ 97%]
tests/test_tablero.py::test_demo_de_un_anio_es_coherente PASSED          [ 98%]
tests/test_tablero.py::test_demo_es_reproducible PASSED                  [100%]

============================== 73 passed in 3.00s ==============================
```

## Pruebas de la interfaz

Con **Vitest** y **Testing Library** sobre un navegador simulado (jsdom). El backend se reemplaza por un servidor falso, así se prueba solo la pantalla: qué manda y qué muestra.

| Archivo | Qué verifica |
|---|---|
| `src/pruebas/sesion.test.jsx` | Login con clave incorrecta y correcta, que después se abra el tablero y los pedidos lleven el token, indicadores con variación, ganancia por canal y stock para atender, sesión vencida que vuelve al login, botón Salir. |
| `src/pruebas/simulador.test.jsx` | Armado del pedido desde el formulario, resultado con costo puesto, precio mínimo y sugerido, comisión del canal elegido, error cuando no hay cotización. |
| `src/pruebas/reportes.test.jsx` | Tablas de rentabilidad por canal y costo puesto por lote, formato de porcentajes. |

```bash
cd frontend
npm test
```

Resultado (26/12/2026):

```
 ✓ src/pruebas/reportes.test.jsx > reportes > muestra rentabilidad por canal y costo puesto por lote
 ✓ src/pruebas/reportes.test.jsx > reportes > formatea porcentajes con un decimal
 ✓ src/pruebas/simulador.test.jsx > armarPedido > convierte el formulario al formato de la API
 ✓ src/pruebas/simulador.test.jsx > pantalla del simulador > manda el pedido y muestra costo puesto, precio mínimo y sugerido
 ✓ src/pruebas/simulador.test.jsx > pantalla del simulador > muestra la comisión del canal elegido
 ✓ src/pruebas/simulador.test.jsx > pantalla del simulador > si no hay cotización muestra el error de la API
 ✓ src/pruebas/sesion.test.jsx > inicio de sesión > sin sesión muestra el login y al ingresar abre el tablero
 ✓ src/pruebas/sesion.test.jsx > inicio de sesión > si el token venció vuelve al login y borra la sesión
 ✓ src/pruebas/sesion.test.jsx > inicio de sesión > el tablero muestra variación, ganancia por canal y stock para atender
 ✓ src/pruebas/sesion.test.jsx > inicio de sesión > salir cierra la sesión
 Test Files  3 passed (3)
      Tests  10 passed (10)
   Start at  02:43:27
   Duration  1.63s (transform 528ms, setup 0ms, collect 1.47s, tests 535ms, environment 1.51s, prepare 211ms)
```

## Prueba contra las APIs reales (26/12/2026)

- **Cotizaciones (dolarapi.com):** se leyó la respuesta real de `/v1/dolares`. Trae los campos `moneda`, `casa`, `nombre`, `compra`, `venta` y `fechaActualizacion`, y las casas oficial, blue, bolsa, contadoconliqui, mayorista, cripto y tarjeta, que coinciden con lo que espera el sistema. Dos filas reales quedaron guardadas en `tests/datos/dolarapi_2026-12-24.json` y una prueba las procesa. Se corrigió la fecha: la API informa la hora en UTC y una cotización de la noche quedaba en el día siguiente.
- **Catálogo (api.pokemontcg.io):** la API respondía con error 502 (servidor caído) al momento de la prueba. El sistema lo informa con un error 502 propio y se puede seguir cargando productos a mano. Queda para volver a probar.

## Prueba manual de la API

Con el servidor levantado se cargó un producto y un lote de 4 cajas a USD 55, envío USD 40, impuestos ARS 60.000 y tipo de cambio 1.200. `GET /lotes/1/costos?margen=0.4&comision_canal=0.12` devolvió costo unitario ARS 93.000,00 y precio sugerido ARS 147.954,55, que coincide con el cálculo a mano.

El 17/12/2026 se levantó la API con una base SQLite nueva, se aplicaron las migraciones, se cargaron los datos de ejemplo con `python -m app.cli demo` y se verificó que el administrador se crea solo al iniciar, que el inicio de sesión devuelve un token y que `/reportes/resumen` y `/reportes/ventas-por-mes` devuelven los datos esperados.

## Pendiente

- Volver a probar el catálogo de Pokémon TCG cuando la API responda.
- Prueba de la interfaz en un navegador real, con el sistema desplegado.
