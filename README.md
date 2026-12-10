# E-commerce Analytics: from data to decisions

> A business analytics case study built on ~99,000 real orders from Olist, a Brazilian e-commerce marketplace (2016–2018).
> It covers the full cycle: data quality and ETL, an interactive dashboard, demand forecasting, a bad-review
> classifier and inventory optimization.

![Executive summary dashboard](dashboard/images/summary.png)

| Deliverable | Link |
| --- | --- |
| Project page | [jorgepaulin.github.io/ecommerce.html](https://jorgepaulin.github.io/ecommerce.html) |
| Interactive dashboard (Tableau Public) | [Open dashboard](https://public.tableau.com/app/profile/jorge.paulin1221/viz/dashboard_ecommerce_1/DASHBOARD) |
| Insights presentation (PDF, 12 slides) | [View presentation](presentation/Ecommerce_Analytics_Presentation.pdf) |
| Code and notebooks | This repository |

## The business problem

> "I sell online, but I don't know which products really pay off, how much I will sell next month,
> or how much inventory to buy without running out or tying up cash."

Every online retailer faces this question. Olist connects thousands of small merchants with Brazil's largest
marketplaces, so its data is a good testing ground for answering it. The project is split into three parts:

| Part | Question | Techniques |
| --- | --- | --- |
| **1. Diagnose** | Which categories, regions and customers drive revenue, and where is it lost? | SQL (DuckDB), star schema, RFM segmentation, Tableau |
| **2. Predict** | How much will each category sell in the coming weeks? Which orders will get a bad review? | Naive baseline, Holt-Winters, SARIMA, Prophet, LightGBM; logistic regression, KNN, decision tree, random forest, XGBoost, SHAP |
| **3. Optimize** | How much inventory should be bought, and how should a limited budget be split? | Monte Carlo simulation, stochastic linear programming (SciPy / HiGHS), sensitivity analysis |

## Key findings

- **Delays destroy ratings:** 63% of late orders get a 1 or 2 star review, vs. 9.5% of on-time orders.
- **Almost nobody buys twice:** only 3% of customers placed more than one order, so growth depends almost entirely on new customers.
- **Revenue is concentrated:** 18 of 74 categories generate 80% of sales, and Black Friday 2017 had 63% more orders than the previous month.
- **Simple forecasts are hard to beat:** out of 5 models, SARIMA wins with a 24% error at 8 weeks, but a plain 4-week average lands almost on par. With under 2 years of history, complexity adds little.
- **Bad reviews can be anticipated:** checking the riskiest 10% of orders catches 38% of all 1–2 star reviews (3.8 times better than random).
- **Same budget, more margin:** with the same money (250,000 BRL a month) and the same warehouse, the optimized purchase plan yields 11.6% more expected margin than splitting the budget in proportion to sales.
- **Stock-outs cost more than stock:** with 25–50% margins, the optimal policy targets ~99.8% service; ordering without safety stock, a common SME rule of thumb, leaves 1.5% of annual margin on the table.

## Notebooks

| # | Notebook | What it does |
| --- | --- | --- |
| 01 | [Data quality](notebooks/01_data_quality.ipynb) | Profiles the 8 source tables and turns every issue into a documented cleaning rule |
| 02 | [ETL and data model](notebooks/02_etl_data_model.ipynb) | Builds and validates the star schema and the headline KPIs |
| 03 | [Exploratory analysis](notebooks/03_eda_customers_rfm.ipynb) | Category Pareto, customer cohorts, RFM segments and delivery delays |
| 04 | [Demand forecast](notebooks/04_demand_forecast.ipynb) | Backtests 5 forecasting models and produces the 8-week forecast |
| 05 | [Review classifier](notebooks/05_review_classifier.ipynb) | Predicts bad reviews at delivery time and explains them |
| 06 | [Inventory optimization](notebooks/06_inventory_optimization.ipynb) | Inventory policy simulation, budget allocation LP and sensitivity analysis |

## Repository structure

```
├── config/assumptions.yaml   # business assumptions (margins, costs, budget)
├── data/raw/                 # original Kaggle CSV files (not versioned)
├── data/processed/           # ETL outputs (not versioned)
├── sql/                      # staging, star schema and Tableau tables in DuckDB
├── src/                      # reusable Python code (ETL, forecast, classifier, optimization)
├── notebooks/                # 01 data quality → 06 optimization
├── dashboard/                # dashboard screenshots and Tableau link
├── presentation/             # final insights presentation (PDF)
└── docs/                     # first look at the data
```

## How to reproduce it

Requires Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Needs Kaggle credentials (Kaggle > Settings > API > Create New Token)
python -m src.download_data

# Builds the data model and exports the clean tables
python -m src.etl
```

Then run the notebooks in order. Notebook 04 writes `data/processed/forecast_weekly.csv`, which notebook 06 uses as input.

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), published on
Kaggle by Olist (see that page for the license). The data is not included in this repository; the script above downloads it.

## Assumptions

The dataset has no costs, margins or inventory. These assumptions are declared in
[`config/assumptions.yaml`](config/assumptions.yaml) and stress-tested with a ±25% sensitivity analysis in notebook 06.

## Author

**Jorge Paulín Salinas** · [Portfolio](https://jorgepaulin.github.io) · [LinkedIn](https://www.linkedin.com/in/jorge-paul%C3%ADn-salinas) · [GitHub](https://github.com/jorgepaulin)
