-- Q5: Relationship between delivery delay and review score
-- Tests the hypothesis: late deliveries cause bad reviews.
-- Delay = actual delivery date - estimated delivery date (positive = late)
-- Scope: delivered orders with both a delivery date and a review, Jan 2017+
-- Finding: Delivery delay has a SHARP, NONLINEAR impact on review scores.
-- Reviews slide gracefully from 4.32 (very early) to 4.03 (on time), then
-- COLLAPSE to 2.71 (slightly late) and 1.70 (very late) — a 1.3-star cliff
-- the moment the promised delivery date is missed.
-- 1-star reviews jump 10x: 6.8% (early) -> 69.7% (very late).
-- ~6.7% of orders are late (~6,400 orders), generating an estimated 4,400 1-star reviews.
-- Interpretation: Customer satisfaction is driven by EXPECTATIONS, not absolute delivery time.
-- Olist's late deliveries are a major driver of the 3% repeat rate (Q4):
-- angry 1-star customers almost certainly don't return.
-- Strategic implication: closing the late-delivery gap is the highest-leverage retention lever.

WITH order_delays AS (
    -- Step 1: compute delivery delay in days, per order
    SELECT
        o.order_id,
        DATE_DIFF('day',
                  o.order_estimated_delivery_date,
                  o.order_delivered_customer_date) AS delay_days,
        r.review_score
    FROM 'data/olist_orders_dataset.csv' AS o
    JOIN 'data/olist_order_reviews_dataset.csv' AS r
        ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
        AND o.order_purchase_timestamp >= '2017-01-01'
        AND o.order_delivered_customer_date IS NOT NULL
        AND o.order_estimated_delivery_date IS NOT NULL
),
bucketed AS (
    -- Step 2: assign each order to a delay bucket
    SELECT
        order_id,
        delay_days,
        review_score,
        CASE
            WHEN delay_days < -10 THEN '1. Very early (>10d)'
            WHEN delay_days < 0   THEN '2. Early (1-10d)'
            WHEN delay_days = 0   THEN '3. On time'
            WHEN delay_days <= 7  THEN '4. Slightly late (1-7d)'
            ELSE                       '5. Very late (>7d)'
        END AS delay_bucket
    FROM order_delays
)
SELECT
    delay_bucket,
    COUNT(*) AS order_count,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(COUNT(*) FILTER (WHERE review_score = 1) * 100.0 / COUNT(*), 1)
        AS pct_one_star,
    ROUND(COUNT(*) FILTER (WHERE review_score = 5) * 100.0 / COUNT(*), 1)
        AS pct_five_star
FROM bucketed
GROUP BY delay_bucket
ORDER BY delay_bucket;