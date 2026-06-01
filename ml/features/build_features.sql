-- Feature engineering for churn prediction
-- Goal: one row per customer at the moment of their first order
-- Target: churned_90d (1 if no second order within 90 days of first)
-- Constraint: features use ONLY data available at or before first-order timestamp

WITH first_orders AS (
    -- Step A: find each customer's first delivered order
    SELECT
        c.customer_unique_id,
        c.customer_state,
        o.order_id,
        o.order_purchase_timestamp AS first_order_ts,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp
        ) AS order_rank
    FROM 'data/olist_orders_dataset.csv' AS o
    JOIN 'data/olist_customers_dataset.csv' AS c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
),
labeled_customers AS (
    -- Filter to only customers whose first order was on or before 2018-05-19
    -- (giving them a full 90-day follow-up window before data ends 2018-08-31)
    SELECT
        customer_unique_id,
        customer_state,
        order_id AS first_order_id,
        first_order_ts
    FROM first_orders
    WHERE order_rank = 1
        AND first_order_ts <= '2018-05-19'
),
second_orders AS (
    -- For each labeled customer, find their second order (if any)
    SELECT
        c.customer_unique_id,
        MIN(o.order_purchase_timestamp) AS second_order_ts
    FROM 'data/olist_orders_dataset.csv' AS o
    JOIN 'data/olist_customers_dataset.csv' AS c
        ON o.customer_id = c.customer_id
    JOIN labeled_customers AS lc
        ON c.customer_unique_id = lc.customer_unique_id
    WHERE o.order_purchase_timestamp > lc.first_order_ts
    GROUP BY c.customer_unique_id
),
target AS (
    -- Compute the churned_90d label
    SELECT
        lc.customer_unique_id,
        lc.customer_state,
        lc.first_order_id,
        lc.first_order_ts,
        CASE
            WHEN so.second_order_ts IS NULL THEN 1  -- never returned
            WHEN DATE_DIFF('day', lc.first_order_ts, so.second_order_ts) > 90 THEN 1
            ELSE 0
        END AS churned_90d
    FROM labeled_customers AS lc
    LEFT JOIN second_orders AS so
        ON lc.customer_unique_id = so.customer_unique_id
),
order_aggregates AS (
    -- Group A + part of E: monetary, count, and seller features from order_items
    SELECT
        oi.order_id,
        SUM(oi.price + oi.freight_value) AS first_order_value,
        SUM(oi.freight_value) / NULLIF(SUM(oi.price + oi.freight_value), 0) AS first_order_freight_pct,
        COUNT(*) AS first_order_item_count,
        COUNT(DISTINCT oi.product_id) AS first_order_distinct_products,
        COUNT(DISTINCT oi.seller_id) AS first_order_distinct_sellers
    FROM 'data/olist_order_items_dataset.csv' AS oi
    GROUP BY oi.order_id
),
payment_aggregates AS (
    -- Group A continued: payment info
    -- Note: one order can have multiple payment rows (split payment).
    -- We take the dominant payment type (largest payment value); after the
    -- rank=1 filter there is exactly one row per order, so MAX just returns it.
    SELECT
        order_id,
        ANY_VALUE(payment_type) AS payment_type,
        MAX(payment_installments) AS payment_installments
    FROM (
        SELECT
            order_id,
            payment_type,
            payment_installments,
            payment_value,
            ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY payment_value DESC) AS pay_rank
        FROM 'data/olist_order_payments_dataset.csv'
    )
    WHERE pay_rank = 1
    GROUP BY order_id
),
product_features AS (
    -- Group D: product features. For multi-item orders, average them.
    SELECT
        oi.order_id,
        AVG(p.product_weight_g) AS avg_product_weight_g,
        AVG(p.product_photos_qty) AS avg_product_photos_qty,
        -- Most expensive item's category (English) is the "main" category
        ANY_VALUE(
            CASE WHEN item_rank = 1
                 THEN COALESCE(t.product_category_name_english, p.product_category_name, 'unknown')
            END
        ) AS first_order_main_category
    FROM (
        SELECT
            order_id,
            product_id,
            price,
            ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY price DESC) AS item_rank
        FROM 'data/olist_order_items_dataset.csv'
    ) AS oi
    LEFT JOIN 'data/olist_products_dataset.csv' AS p
        ON oi.product_id = p.product_id
    LEFT JOIN 'data/product_category_name_translation.csv' AS t
        ON p.product_category_name = t.product_category_name
    GROUP BY oi.order_id
),
seller_geography AS (
    -- Group E continued: was the order cross-state?
    SELECT
        oi.order_id,
        ANY_VALUE(s.seller_state) AS main_seller_state
    FROM (
        SELECT
            order_id,
            seller_id,
            price,
            ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY price DESC) AS seller_rank
        FROM 'data/olist_order_items_dataset.csv'
    ) AS oi
    LEFT JOIN 'data/olist_sellers_dataset.csv' AS s
        ON oi.seller_id = s.seller_id
    WHERE oi.seller_rank = 1
    GROUP BY oi.order_id
)
SELECT
    t.customer_unique_id,
    t.churned_90d,
    
    -- Group A: monetary
    oa.first_order_value,
    oa.first_order_freight_pct,
    oa.first_order_item_count,
    oa.first_order_distinct_products,
    pa.payment_type,
    pa.payment_installments,
    
    -- Group B: temporal
    EXTRACT(DOW FROM t.first_order_ts) AS purchase_dow,
    EXTRACT(HOUR FROM t.first_order_ts) AS purchase_hour,
    EXTRACT(MONTH FROM t.first_order_ts) AS purchase_month,
    CASE WHEN EXTRACT(DOW FROM t.first_order_ts) IN (0, 6) THEN 1 ELSE 0 END AS is_weekend,
    
    -- Group C: geographic
    t.customer_state,
    
    -- Group D: product
    pf.first_order_main_category,
    pf.avg_product_weight_g,
    pf.avg_product_photos_qty,
    
    -- Group E: seller / cross-state
    oa.first_order_distinct_sellers,
    sg.main_seller_state,
    CASE WHEN t.customer_state != sg.main_seller_state THEN 1 ELSE 0 END AS is_cross_state

FROM target AS t
LEFT JOIN order_aggregates AS oa ON t.first_order_id = oa.order_id
LEFT JOIN payment_aggregates AS pa ON t.first_order_id = pa.order_id
LEFT JOIN product_features AS pf ON t.first_order_id = pf.order_id
LEFT JOIN seller_geography AS sg ON t.first_order_id = sg.order_id;