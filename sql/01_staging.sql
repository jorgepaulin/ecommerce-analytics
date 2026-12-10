-- 01_staging.sql
-- Staging layer: reads the original CSV files with explicit types and clean column names.
-- {raw} is replaced with the data/raw folder by src/etl.py.

CREATE OR REPLACE VIEW stg_orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    CAST(order_purchase_timestamp      AS TIMESTAMP) AS purchased_at,
    CAST(order_approved_at             AS TIMESTAMP) AS approved_at,
    CAST(order_delivered_carrier_date  AS TIMESTAMP) AS shipped_at,
    CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
    CAST(order_estimated_delivery_date AS TIMESTAMP) AS estimated_delivery_at
FROM read_csv_auto('{raw}/olist_orders_dataset.csv');

CREATE OR REPLACE VIEW stg_order_items AS
SELECT
    order_id,
    order_item_id,
    product_id,
    seller_id,
    CAST(price         AS DOUBLE) AS price,
    CAST(freight_value AS DOUBLE) AS freight
FROM read_csv_auto('{raw}/olist_order_items_dataset.csv');

CREATE OR REPLACE VIEW stg_payments AS
SELECT
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    CAST(payment_value AS DOUBLE) AS payment_value
FROM read_csv_auto('{raw}/olist_order_payments_dataset.csv');

CREATE OR REPLACE VIEW stg_reviews AS
SELECT
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    CAST(review_creation_date    AS TIMESTAMP) AS review_created_at,
    CAST(review_answer_timestamp AS TIMESTAMP) AS review_answered_at
FROM read_csv_auto('{raw}/olist_order_reviews_dataset.csv');

CREATE OR REPLACE VIEW stg_customers AS
SELECT
    customer_id,
    customer_unique_id,
    LPAD(CAST(customer_zip_code_prefix AS VARCHAR), 5, '0') AS zip_prefix,
    customer_city  AS city,
    customer_state AS state
FROM read_csv_auto('{raw}/olist_customers_dataset.csv');

CREATE OR REPLACE VIEW stg_sellers AS
SELECT
    seller_id,
    LPAD(CAST(seller_zip_code_prefix AS VARCHAR), 5, '0') AS zip_prefix,
    seller_city  AS city,
    seller_state AS state
FROM read_csv_auto('{raw}/olist_sellers_dataset.csv');

CREATE OR REPLACE VIEW stg_products AS
SELECT
    product_id,
    product_category_name,
    product_name_lenght        AS name_length,
    product_description_lenght AS description_length,
    product_photos_qty         AS photos_qty,
    product_weight_g           AS weight_g,
    product_length_cm          AS length_cm,
    product_height_cm          AS height_cm,
    product_width_cm           AS width_cm
FROM read_csv_auto('{raw}/olist_products_dataset.csv');

CREATE OR REPLACE VIEW stg_category_translation AS
SELECT product_category_name, product_category_name_english
FROM read_csv_auto('{raw}/product_category_name_translation.csv');
