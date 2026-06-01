-- Q3: Revenue concentration — what share of revenue comes from the top 10% of sellers?
-- Tests the Pareto principle (80/20) on the seller side of the marketplace.
-- Finding: Extreme revenue concentration. Top 10% of sellers (295 of 2,943) = 66.2% of revenue.
-- Top 20% = 81.6%, top 50% = 96.4%. Bottom half of sellers contribute just 3.6%.
-- Platform risk: revenue is dependent on a small cohort of power sellers.
-- Strategic implication: diversifying the seller base is a priority for Olist.

WITH seller_revenue AS (
    -- Step 1: total revenue per seller
    SELECT
        oi.seller_id,
        SUM(oi.price + oi.freight_value) AS revenue
    FROM 'data/olist_orders_dataset.csv' AS o
    JOIN 'data/olist_order_items_dataset.csv' AS oi
        ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
    GROUP BY oi.seller_id
),
ranked_sellers AS (
    -- Step 2: rank sellers and assign percentile buckets
    SELECT
        seller_id,
        revenue,
        NTILE(10) OVER (ORDER BY revenue DESC) AS decile
    FROM seller_revenue
),
decile_summary AS (
    -- Step 3: aggregate by decile
    SELECT
        decile,
        COUNT(*) AS seller_count,
        ROUND(SUM(revenue), 2) AS decile_revenue,
        ROUND(SUM(revenue) * 100.0 / SUM(SUM(revenue)) OVER (), 2) AS pct_of_total_revenue
    FROM ranked_sellers
    GROUP BY decile
)
SELECT * FROM decile_summary ORDER BY decile;