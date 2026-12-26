# Bitácora de avance

| Fecha | Avance |
|---|---|
| 19/11/2026 | Propuesta enviada al docente: sistema de gestión de importación y reventa de cartas TCG con React, FastAPI y PostgreSQL. |
| 15/12/2026 | Se reprograma la defensa para la mesa del 11/02/2027 (cronograma de febrero: primer encuentro en diciembre, segundo en enero, tercero en febrero). Ficha de propuesta completa. Repositorio creado. Modelo de datos, cálculo de costo real por producto, API REST (productos, lotes, costos, stock, ventas, rentabilidad), cliente del catálogo público y primera versión de la interfaz en React. 13 pruebas automatizadas pasando. Diagramas UML de casos de uso, clases y secuencia. |
| 17/12/2026 | Inicio de sesión con roles (administrador y vendedor) y claves cifradas. Comisión configurable por canal y anulación de ventas. Cotizaciones del dólar, manuales o desde una API pública. Reportes: tablero, ventas por mes, rentabilidad por producto, stock valorizado y exportación CSV. Migraciones con Alembic. Contenedores Docker y guía de despliegue. Interfaz con tablero, reportes, cotizaciones y configuración. 50 pruebas automatizadas pasando. |
| 26/12/2026 | Costo puesto con desglose (compra, envío, impuestos, otros) y recargo de importación por lote y en el tablero. Simulador de compra para calcular costo puesto, precio mínimo y precio sugerido antes de comprar. Precio sugerido con el costo fijo del canal. Reportes de rentabilidad por canal y costo por lote. Formato de la API del dólar verificado contra la respuesta real y fecha corregida a la hora de Argentina; la API del catálogo estaba caída. Pruebas de pantallas con Vitest. 66 pruebas del backend y 9 de la interfaz pasando. |
| 26/12/2026 (noche) | Rediseño de la interfaz como tablero de estadística: menú lateral, tipografía Inter, paleta de colores validada para daltonismo y modo oscuro. Tablero con 8 indicadores (variación contra el mes anterior, ticket promedio, margen, ventas de 12 meses, stock valorizado, recargo de importación, dólar) y gráficos propios en SVG: ventas y ganancia por mes, ventas por día, dólar de 45 días, ganancia por canal, por tipo y por producto, stock para atender. Reportes con selector de período, gráficos y tablas ampliadas. Nuevos datos: ventas por día, por tipo de producto y días de cobertura de stock. Datos de ejemplo de un año. Versión de demostración que se abre en el navegador sin servidor. 73 pruebas del backend y 10 de la interfaz pasando. |
| 26/12/2026 (ficha) | Se actualiza la ficha de propuesta para que describa el sistema actual: suma al alcance el inicio de sesión con roles, las comisiones por canal, la cotización del dólar desde una API pública, el tablero y los reportes, y el simulador de compra. Se quitan de lo que queda fuera del alcance los usuarios con roles y la cotización automática del tipo de cambio, que ya están hechos. |

## Próximos pasos

| Etapa | Fecha objetivo | Qué incluye |
|---|---|---|
| Antes de la defensa | Enero y febrero 2027 | Publicación en la nube, nueva prueba del catálogo, ajustes con lo que pida el docente. |
| Antes de la defensa | Febrero 2027 | Guía de uso con capturas, demo grabada. |
| Defensa final | 11/02/2027 | Presentación comercial y técnica, demo grabada y demo en vivo. |
