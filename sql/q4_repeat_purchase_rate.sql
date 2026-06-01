-- Q4: Repeat purchase rate — what % of customers placed more than one order?
-- CRITICAL: use customer_unique_id (the actual person), NOT customer_id (per-order).
-- Scope: delivered orders, Jan 2017+
-- Finding: SEVERE retention problem. 3.0% repeat purchase rate over Jan 2017 – Aug 2018.
-- 90,315 of 93,104 customers (97%) ordered only once.
-- Avg orders per customer = 1.033 (essentially one-and-done).
-- Caveat: 20-month window introduces right-censoring — some "one-time" customers
--   may return after data ends. True repeat rate likely higher but still low.
-- This finding motivates the Week 2 churn prediction model: targeting
--   intervention at one-time customers is the highest-leverage opportunity.

WITH customer_order_counts AS (
    -- Step 1: count distinct orders per unique customer (the real person)
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS order_count
    FROM 'data/olist_orders_dataset.csv' AS o
    JOIN 'data/olist_customers_dataset.csv' AS c
        ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
    GROUP BY c.customer_unique_id
)
SELECT
    COUNT(*) AS total_customers,
    COUNT(*) FILTER (WHERE order_count >= 2) AS repeat_customers,
    COUNT(*) FILTER (WHERE order_count = 1) AS one_time_customers,
    ROUND(COUNT(*) FILTER (WHERE order_count >= 2) * 100.0 / COUNT(*), 2)
        AS repeat_rate_pct,
    ROUND(AVG(order_count), 3) AS avg_orders_per_customer,
    MAX(order_count) AS max_orders_by_any_customer
FROM customer_order_counts;