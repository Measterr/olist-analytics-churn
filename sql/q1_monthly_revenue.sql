-- Q1: Monthly revenue trend
-- Revenue = price + freight_value (GMV)
-- Scope = delivered orders only
-- Finding: Revenue grew ~9x from Jan 2017 ($127K) to Nov 2017 peak ($1.15M, Black Friday),
-- then plateaued at ~$1.0-1.1M monthly through Aug 2018 (end of data).
-- Sep/Oct/Dec 2016 excluded from trend analysis (pre-launch / pilot data: <300 orders combined).

SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp) AS month,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS revenue,
    COUNT(DISTINCT o.order_id) AS order_count
FROM 'data/olist_orders_dataset.csv' AS o
JOIN 'data/olist_order_items_dataset.csv' AS oi
    ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
    AND o.order_purchase_timestamp >= '2017-01-01'GROUP BY month
ORDER BY month;