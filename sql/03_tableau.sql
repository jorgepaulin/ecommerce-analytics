-- 03_tableau.sql
-- Dos tablas "anchas" con nombres en español, pensadas para Tableau.
-- Se relacionan en Tableau por id_pedido.

CREATE OR REPLACE TABLE tableau_pedidos AS
SELECT
    o.order_id                          AS id_pedido,
    o.customer_unique_id                AS id_cliente,
    o.purchase_date                     AS fecha_compra,
    o.order_status                      AS estado,
    o.is_canceled                       AS cancelado,
    o.customer_state                    AS estado_cliente,
    o.n_items                           AS articulos,
    ROUND(o.items_value, 2)             AS venta_productos,
    ROUND(o.freight_value, 2)           AS flete,
    ROUND(o.payment_total, 2)           AS pagado,
    o.main_payment_type                 AS metodo_pago,
    o.installments                      AS meses_pago,
    o.review_score                      AS calificacion,
    o.review_score <= 2                 AS resena_negativa,
    ROUND(o.delivery_days, 1)           AS dias_entrega,
    o.delay_days                        AS dias_retraso,
    o.is_late                           AS llego_tarde,
    s.segment                           AS segmento_cliente,
    s.frequency                         AS compras_del_cliente
FROM fct_orders o
LEFT JOIN customer_segments s USING (customer_unique_id);

CREATE OR REPLACE TABLE tableau_articulos AS
SELECT
    i.order_id                          AS id_pedido,
    i.order_item_id                     AS linea,
    i.product_id                        AS id_producto,
    i.category                          AS categoria,
    i.seller_id                         AS id_vendedor,
    i.seller_state                      AS estado_vendedor,
    i.is_interstate                     AS envio_entre_estados,
    ROUND(i.price, 2)                   AS precio,
    ROUND(i.freight, 2)                 AS flete_articulo
FROM fct_order_items i;
