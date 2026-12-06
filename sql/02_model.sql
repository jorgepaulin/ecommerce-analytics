-- 02_model.sql
-- Modelo estrella: dimensiones de cliente, producto, vendedor y fecha;
-- hechos a nivel línea de pedido y a nivel pedido; RFM por cliente.
-- Cada regla de limpieza está comentada con [Rn] y se documenta en notebooks/01.

-- [R1] Reseñas: 555 pedidos tienen más de una reseña. Se conserva la más reciente.
CREATE OR REPLACE TABLE int_reviews AS
SELECT order_id, review_score, review_created_at,
       review_comment_message IS NOT NULL AS has_comment
FROM stg_reviews
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id
                           ORDER BY review_answered_at DESC, review_created_at DESC) = 1;

-- [R2] Pagos: se agregan por pedido (un pedido puede pagarse con varios métodos).
CREATE OR REPLACE TABLE int_payments AS
SELECT
    order_id,
    SUM(payment_value)                       AS payment_total,
    MAX(payment_installments)                AS installments,
    ARG_MAX(payment_type, payment_value)     AS main_payment_type,
    COUNT(*)                                 AS n_payments
FROM stg_payments
GROUP BY order_id;

-- ---------- Dimensiones ----------

-- [R3] Cliente: customer_id cambia en cada pedido; la persona real es customer_unique_id.
CREATE OR REPLACE TABLE dim_customer AS
SELECT
    customer_unique_id,
    ANY_VALUE(zip_prefix) AS zip_prefix,
    ANY_VALUE(city)       AS city,
    ANY_VALUE(state)      AS state
FROM stg_customers
GROUP BY customer_unique_id;

-- [R4] Producto: 610 productos sin categoría -> 'sin_categoria'.
-- [R5] Dos categorías sin traducción al inglés -> se traducen a mano.
-- [R6] 2 productos sin peso/medidas -> volumen nulo (se excluyen de la optimización por volumen).
CREATE OR REPLACE TABLE dim_product AS
SELECT
    p.product_id,
    COALESCE(p.product_category_name, 'sin_categoria') AS category_pt,
    COALESCE(
        t.product_category_name_english,
        CASE p.product_category_name
            WHEN 'pc_gamer' THEN 'pc_gamer'
            WHEN 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'portable_kitchen_appliances'
            ELSE 'unknown'
        END) AS category,
    p.photos_qty,
    p.weight_g,
    p.length_cm * p.height_cm * p.width_cm / 1e6 AS volume_m3
FROM stg_products p
LEFT JOIN stg_category_translation t USING (product_category_name);

CREATE OR REPLACE TABLE dim_seller AS
SELECT seller_id, zip_prefix, city, state FROM stg_sellers;

CREATE OR REPLACE TABLE dim_date AS
SELECT
    CAST(d AS DATE)                   AS date,
    YEAR(d)                           AS year,
    MONTH(d)                          AS month,
    STRFTIME(d, '%Y-%m')              AS year_month,
    CAST(DATE_TRUNC('week', d) AS DATE) AS week_start,
    ISODOW(d)                         AS day_of_week,
    ISODOW(d) >= 6                    AS is_weekend
FROM RANGE(TIMESTAMP '2016-09-01', TIMESTAMP '2018-11-01', INTERVAL 1 DAY) r(d);

-- ---------- Hechos ----------

-- [R7] Métricas de entrega solo para pedidos 'delivered' con fecha de entrega (8 no la tienen).
-- [R8] 166 pedidos con fecha de envío anterior a la compra: el tiempo de envío se marca nulo.
-- [R9] 775 pedidos sin artículos (casi todos cancelados o no disponibles) no aparecen en los hechos por línea.
CREATE OR REPLACE TABLE fct_orders AS
SELECT
    o.order_id,
    c.customer_unique_id,
    o.order_status,
    o.order_status IN ('canceled', 'unavailable')           AS is_canceled,
    o.purchased_at,
    CAST(o.purchased_at AS DATE)                            AS purchase_date,
    c.state                                                 AS customer_state,
    i.n_items,
    i.items_value,
    i.freight_value,
    pay.payment_total,
    pay.main_payment_type,
    pay.installments,
    r.review_score,
    r.has_comment,
    CASE WHEN o.order_status = 'delivered' AND o.delivered_at IS NOT NULL
         THEN DATE_DIFF('hour', o.purchased_at, o.delivered_at) / 24.0 END       AS delivery_days,
    CASE WHEN o.order_status = 'delivered' AND o.delivered_at IS NOT NULL
         THEN DATE_DIFF('day', CAST(o.estimated_delivery_at AS DATE), CAST(o.delivered_at AS DATE)) END
                                                                                 AS delay_days,
    CASE WHEN o.order_status = 'delivered' AND o.delivered_at IS NOT NULL
         THEN o.delivered_at > o.estimated_delivery_at + INTERVAL 1 DAY END      AS is_late,
    CASE WHEN o.shipped_at >= o.purchased_at
         THEN DATE_DIFF('hour', o.purchased_at, o.shipped_at) / 24.0 END         AS days_to_ship
FROM stg_orders o
JOIN stg_customers c USING (customer_id)
LEFT JOIN (
    SELECT order_id, COUNT(*) AS n_items, SUM(price) AS items_value, SUM(freight) AS freight_value
    FROM stg_order_items GROUP BY order_id
) i USING (order_id)
LEFT JOIN int_payments pay USING (order_id)
LEFT JOIN int_reviews r USING (order_id);

CREATE OR REPLACE TABLE fct_order_items AS
SELECT
    oi.order_id,
    oi.order_item_id,
    o.customer_unique_id,
    oi.product_id,
    p.category,
    oi.seller_id,
    o.purchase_date,
    o.order_status,
    o.is_canceled,
    o.customer_state,
    s.state                               AS seller_state,
    o.customer_state <> s.state           AS is_interstate,
    oi.price,
    oi.freight,
    oi.price + oi.freight                 AS total,
    o.review_score,
    o.delivery_days,
    o.is_late
FROM stg_order_items oi
JOIN fct_orders o  USING (order_id)
JOIN dim_product p USING (product_id)
JOIN dim_seller s  USING (seller_id);

-- ---------- RFM por cliente ----------
-- [R10] Solo pedidos no cancelados. Fecha de referencia: día siguiente a la última compra.
CREATE OR REPLACE TABLE customer_rfm AS
WITH base AS (
    SELECT customer_unique_id,
           MAX(purchase_date)        AS last_purchase,
           COUNT(DISTINCT order_id)  AS frequency,
           SUM(payment_total)        AS monetary
    FROM fct_orders
    WHERE NOT is_canceled AND payment_total IS NOT NULL
    GROUP BY customer_unique_id
), ref AS (SELECT MAX(last_purchase) + 1 AS ref_date FROM base)
SELECT
    b.customer_unique_id,
    DATE_DIFF('day', b.last_purchase, ref.ref_date) AS recency_days,
    b.frequency,
    ROUND(b.monetary, 2)                            AS monetary,
    NTILE(5) OVER (ORDER BY DATE_DIFF('day', b.last_purchase, ref.ref_date) DESC, b.customer_unique_id) AS r_score,
    CASE WHEN b.frequency >= 3 THEN 5 WHEN b.frequency = 2 THEN 4 ELSE 1 END       AS f_score,
    NTILE(5) OVER (ORDER BY b.monetary, b.customer_unique_id)                                          AS m_score
FROM base b, ref;

CREATE OR REPLACE TABLE customer_segments AS
SELECT *,
    CASE
        WHEN f_score >= 4 AND r_score >= 4                 THEN 'Leales'
        WHEN f_score >= 4                                  THEN 'Leales en riesgo'
        WHEN r_score >= 4 AND m_score >= 4                 THEN 'Nuevos de alto valor'
        WHEN r_score >= 4                                  THEN 'Nuevos'
        WHEN r_score <= 2 AND m_score >= 4                 THEN 'Alto valor perdidos'
        WHEN r_score <= 2                                  THEN 'Perdidos'
        ELSE 'Ocasionales'
    END AS segment
FROM customer_rfm;
