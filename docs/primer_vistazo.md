# Primer vistazo a los datos (semana 1)

Revisión rápida de 8 de las 9 tablas (sin geolocalización), antes del diagnóstico formal de la semana 2.

| Tabla | Filas | Columnas | Celdas nulas |
| --- | --- | --- | --- |
| orders | 99,441 | 8 | 4,908 |
| order_items | 112,650 | 7 | 0 |
| order_payments | 103,886 | 5 | 0 |
| order_reviews | 100,000 | 7 | 146,532 (sobre todo título y comentario vacíos) |
| customers | 99,441 | 5 | 0 |
| sellers | 3,095 | 4 | 0 |
| products | 32,951 | 9 | 2,448 |
| category_translation | 71 | 2 | 0 |

## Hallazgos que guían las siguientes semanas

- **Ventas:** 13.6 millones de BRL en productos y 2.25 millones en flete.
- **Estados del pedido:** 96,478 entregados (97%); 625 cancelados y 609 "no disponibles".
- **Periodo útil:** de enero 2017 a agosto 2018. 2016 tiene solo 329 pedidos y sept–oct 2018 solo 20, así que se excluyen del pronóstico.
- **Black Friday:** noviembre 2017 tiene 7,544 pedidos, 63% más que octubre. Es el pico más claro de la serie.
- **Recompra:** solo 3.1% de los 96,096 clientes únicos compró más de una vez. La retención es el problema de clientes más grande.
- **Reseñas:** 57% dan 5 estrellas, pero 15% dan 1 o 2. Ese 15% es el objetivo del clasificador.
- **Ojo:** la tabla de reseñas puede traer 99,224 o 100,000 filas según la versión del dataset; hay que revisar duplicados por `review_id`.
