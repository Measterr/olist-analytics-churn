-- Q2: Top product categories by revenue
-- Revenue = price + freight_value (GMV), delivered orders only, Jan 2017+
-- Translates Portuguese category names to English via the translation table
-- Finding: Marketplace is fragmented — no category exceeds 9.2% of revenue (health_beauty).
-- Top 15 categories = 76.5% of revenue, leaving 24% in the long tail.
-- Avg order value varies 2x across top categories (watches_gifts $230 vs bed_bath_table $132).
-- Data quality flag: 'cool_stuff' (4.5% of revenue) appears to be a catch-all bucket.
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    ROUND(SUM(oi.price + oi.freight_value), 2) AS revenue,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(SUM(oi.price + oi.freight_value) * 100.0 /
          SUM(SUM(oi.price + oi.freight_value)) OVER (), 2) AS pct_of_total_revenue
FROM 'data/olist_orders_dataset.csv' AS o
JOIN 'data/olist_order_items_dataset.csv' AS oi
    ON o.order_id = oi.order_id
LEFT JOIN 'data/olist_products_dataset.csv' AS p
    ON oi.product_id = p.product_id
LEFT JOIN 'data/product_category_name_translation.csv' AS t
    ON p.product_category_name = t.product_category_name
WHERE o.order_status = 'delivered'
    AND o.order_purchase_timestamp >= '2017-01-01'
GROUP BY category
ORDER BY revenue DESC
LIMIT 15;