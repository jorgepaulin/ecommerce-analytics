# Dashboard (Tableau Public)

**Link:** [Tableau Public](https://public.tableau.com/app/profile/jorge.paulin1221/viz/dashboard_ecommerce_1/DASHBOARD)

Cuatro vistas, recorridas como Historia:

1. **Resumen ejecutivo:** ventas, pedidos, ticket promedio, calificación y % de entregas tarde.
2. **Productos:** top categorías y Pareto (18 de 74 categorías generan el 80% de las ventas).
3. **Clientes:** mapa de ventas, segmentos RFM y % de clientes que repiten.
4. **Entrega y satisfacción:** reseñas negativas según la entrega, días de entrega y retraso por estado.

**Datos:** `data/processed/tableau_pedidos.csv` y `data/processed/tableau_articulos.csv`, generados por
`python -m src.etl` (ver `sql/03_tableau.sql`). Se relacionan en Tableau por `id_pedido`.
