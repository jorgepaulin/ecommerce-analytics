# First look at the data

A quick review of 8 of the 9 tables (geolocation excluded), done before the formal data quality diagnosis in notebook 01.

| Table | Rows | Columns | Null cells |
| --- | --- | --- | --- |
| orders | 99,441 | 8 | 4,908 |
| order_items | 112,650 | 7 | 0 |
| order_payments | 103,886 | 5 | 0 |
| order_reviews | 100,000 | 7 | 146,532 (mostly empty titles and comments) |
| customers | 99,441 | 5 | 0 |
| sellers | 3,095 | 4 | 0 |
| products | 32,951 | 9 | 2,448 |
| category_translation | 71 | 2 | 0 |

## Findings that shaped the rest of the project

- **Sales:** 13.6 million BRL in products and 2.25 million in freight.
- **Order status:** 96,478 delivered (97%); 625 canceled and 609 "unavailable".
- **Useful period:** January 2017 to August 2018. 2016 has only 329 orders and Sep–Oct 2018 only 20, so they are excluded from the forecast.
- **Black Friday:** November 2017 has 7,544 orders, 63% more than October. It is the clearest peak in the series.
- **Repeat purchases:** only 3.1% of the 96,096 unique customers bought more than once. Retention is the biggest customer problem.
- **Reviews:** 57% give 5 stars, but 15% give 1 or 2. That 15% is the target of the classifier.
- **Watch out:** depending on the dataset version, the reviews table can have 99,224 or 100,000 rows; check for duplicates by `review_id`.
