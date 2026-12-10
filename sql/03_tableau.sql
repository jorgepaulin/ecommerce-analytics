-- 03_tableau.sql
-- Two wide, analyst-friendly tables for Tableau.
-- They are related in Tableau through order_id.

CREATE OR REPLACE TABLE tableau_orders AS
SELECT
    o.order_id,
    o.customer_unique_id                AS customer_id,
    o.purchase_date,
    o.order_status,
    o.is_canceled,
    o.customer_state,
    o.n_items                           AS items,
    ROUND(o.items_value, 2)             AS product_sales,
    ROUND(o.freight_value, 2)           AS freight,
    ROUND(o.payment_total, 2)           AS amount_paid,
    o.main_payment_type                 AS payment_method,
    o.installments,
    o.review_score,
    o.review_score <= 2                 AS is_negative_review,
    ROUND(o.delivery_days, 1)           AS delivery_days,
    o.delay_days,
    o.is_late,
    s.segment                           AS customer_segment,
    s.frequency                         AS customer_orders
FROM fct_orders o
LEFT JOIN customer_segments s USING (customer_unique_id);

CREATE OR REPLACE TABLE tableau_items AS
SELECT
    i.order_id,
    i.order_item_id                     AS line,
    i.product_id,
    i.category,
    i.seller_id,
    i.seller_state,
    i.is_interstate,
    ROUND(i.price, 2)                   AS price,
    ROUND(i.freight, 2)                 AS item_freight
FROM fct_order_items i;
