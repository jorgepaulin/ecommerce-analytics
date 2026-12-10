# Analítica de e-commerce: de los datos a la decisión

> Proyecto de portafolio de business analytics con datos reales de ~99,000 pedidos del marketplace brasileño Olist (2016–2018).
> Recorre el ciclo completo: diagnóstico y ETL, dashboard, pronóstico de demanda y optimización de inventario.

**Estado:** en construcción · Semana 6 de 8 (dashboard, modelos predictivos y optimización listos)

| Entregable | Link |
| --- | --- |
| Página del proyecto | _próximamente_ |
| Dashboard (Tableau Public) | [Ver dashboard](https://public.tableau.com/app/profile/jorge.paulin1221/viz/dashboard_ecommerce_1/DASHBOARD) |
| Presentación de insights (PDF) | _próximamente_ |

## El problema de negocio

> "Vendo en línea, pero no sé qué productos me dejan más, cuánto voy a vender el próximo mes,
> ni cuánto inventario comprar sin quedarme sin producto o con capital parado."

Es la pregunta de cualquier comercio que vende en línea. Olist conecta a miles de pequeños comercios
con los grandes marketplaces de Brasil, así que sus datos son un buen laboratorio para responderla.

| Pregunta | Tipo de análisis | Técnicas |
| --- | --- | --- |
| ¿Qué categorías, regiones y clientes generan el ingreso, y dónde se pierde? | Descriptiva | SQL (DuckDB), modelo estrella, RFM, Tableau |
| ¿Cuánto se venderá por categoría en las próximas semanas? | Predictiva | Holt-Winters, SARIMA, Prophet, LightGBM; clasificador de reseñas (KNN, árbol, RF, XGBoost) |
| ¿Cuánto inventario comprar y cómo repartir el presupuesto? | Prescriptiva | Simulación Monte Carlo, programación lineal estocástica (SciPy/HiGHS) |

## Primeros hallazgos

- **Los retrasos destruyen la calificación:** 63% de los pedidos que llegan tarde reciben 1 o 2 estrellas, contra 9.5% de los que llegan a tiempo.
- **Casi nadie vuelve a comprar:** solo 3% de los clientes compró más de una vez.
- **Black Friday:** noviembre 2017 tuvo 63% más pedidos que octubre.
- **Pronóstico:** de 5 modelos, SARIMA gana con 24% de error a 8 semanas, pero un promedio simple de 4 semanas queda casi igual: con menos de 2 años de historia, la complejidad aporta poco.
- **Malas reseñas:** revisando el 10% de pedidos más riesgosos se detecta el 38% de las reseñas de 1 o 2 estrellas.
- **Presupuesto de compra:** con el mismo dinero (250,000 BRL al mes) y la misma bodega, el reparto optimizado deja 11.6% más margen esperado que repartir en proporción a las ventas.
- **Inventario:** con márgenes de 25–50%, conviene apuntar a ~99.8% de nivel de servicio; pedir sin stock de seguridad, la regla común en PYMEs, deja 1.5% del margen anual en la mesa.

Notebooks: [01 diagnóstico](notebooks/01_diagnostico_calidad.ipynb) · [02 ETL](notebooks/02_etl_modelo_datos.ipynb) · [03 exploratorio](notebooks/03_eda_clientes_rfm.ipynb) · [04 pronóstico](notebooks/04_pronostico_demanda.ipynb) · [05 clasificador](notebooks/05_clasificador_resenas.ipynb) · [06 optimización](notebooks/06_optimizacion_inventario.ipynb)

## Estructura

```
├── config/supuestos.yaml   # supuestos de negocio (márgenes, costos, presupuesto)
├── data/raw/               # CSV de Kaggle (no se versionan)
├── data/processed/         # salidas del ETL
├── sql/                    # modelo estrella en DuckDB
├── notebooks/              # 01 diagnóstico → 06 optimización
├── src/                    # código reutilizable
├── dashboard/              # capturas y link de Tableau
├── presentation/           # presentación final
└── site/                   # página web (Quarto + GitHub Pages)
```

## Cómo reproducirlo

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Requiere credenciales de Kaggle (Kaggle > Settings > API > Create New Token)
python -m src.download_data

# Construye el modelo de datos y exporta las tablas limpias
python -m src.etl
```

## Datos

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), publicado en Kaggle
por Olist (consulta la licencia en esa página). Los datos no se incluyen en el repositorio; se descargan con el script.

## Supuestos

El dataset no trae costos, márgenes ni inventario. Los supuestos están declarados en
[`config/supuestos.yaml`](config/supuestos.yaml) y se prueban con análisis de sensibilidad (±25%).

## Autor

Jorge Paulin · [LinkedIn](#) · [Portafolio](#)
