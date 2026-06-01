# Olist E-Commerce: A Retention Crisis in Plain Sight

A SQL-based analysis of 100K orders from Brazilian marketplace Olist, identifying
why explosive 2017 growth plateaued in 2018 — and what should be done about it.

**Stack:** SQL (DuckDB) · Python (pandas, matplotlib) · Power BI

---

## Executive Summary

Analyzing Olist's order data from January 2017 to August 2018, I found that
the platform's growth plateau in 2018 is not primarily an acquisition problem
but a **retention crisis**, driven in part by **operational failures in delivery**.

- **Revenue grew 9x in 2017** ($127K → $1.15M monthly), then **plateaued at ~$1.0M/month** through 2018.
- **97% of customers never return** after their first order — a 3.0% repeat purchase rate.
- **Revenue concentration is extreme**: the top 10% of sellers (295 out of 2,943) generate 66% of revenue.
- **Late deliveries collapse review scores**: from 4.32 stars (early) to 1.70 stars (very late), with 1-star reviews jumping from 7% to 70%.
- The retention problem and the delivery problem are linked: late deliveries almost certainly drive non-return behavior.

**Strategic recommendation:** Olist's highest-leverage opportunity is not more
marketing — it's reducing the ~6.7% of orders that arrive late, which generate
disproportionate negative reviews and likely permanent customer loss.

---

## 1. Revenue trajectory: 9x growth, then plateau

![Monthly Revenue](charts/01_revenue_trend.png)

Olist scaled rapidly through 2017, growing from $127K in January to a Black Friday
peak of $1.15M in November — a 9x increase in 11 months. From January 2018 onward,
monthly revenue stabilized in the $1.0–1.1M range and **did not grow further** for
the remaining 8 months of available data.

This pattern — rapid growth followed by sudden flattening — typically indicates
that customer acquisition rates have stopped outpacing customer churn. The next
questions investigate which side of that equation is broken.

*(SQL: [`sql/q1_monthly_revenue.sql`](sql/q1_monthly_revenue.sql))*

---

## 2. A fragmented marketplace with no hero category

The top 15 product categories together account for 76.5% of revenue. No single
category exceeds 9.2%.

| Rank | Category | Revenue | % of total |
|------|----------|---------|------------|
| 1 | Health & beauty | $1.41M | 9.2% |
| 2 | Watches & gifts | $1.26M | 8.2% |
| 3 | Bed, bath & table | $1.22M | 8.0% |
| 4 | Sports & leisure | $1.12M | 7.3% |
| 5 | Computers & accessories | $1.03M | 6.7% |

The remaining 24% of revenue lives in a long tail of smaller categories. Average
order value varies ~2x across the top tier (watches at ~$230, bed/bath at ~$132),
suggesting category-level segmentation would be valuable for any future marketing work.

**Data quality note:** the category `cool_stuff` ranks #8 with 4.5% of revenue but
is poorly defined — likely a catch-all bucket. Worth flagging to Olist's catalog team.

*(SQL: [`sql/q2_top_categories.sql`](sql/q2_top_categories.sql))*

---

## 3. Revenue concentration: 10% of sellers carry 66% of the platform

Among 2,943 active sellers, revenue is severely concentrated:

| Seller decile | % of revenue |
|---------------|--------------|
| Top 10% | **66.2%** |
| Top 20% | 81.6% |
| Top 50% | 96.4% |
| Bottom 50% | 3.6% |

This is more extreme than the textbook 80/20 distribution. It implies meaningful
**platform risk on the supply side**: losing even 50 of the top 295 sellers (to a
competitor like Mercado Libre, or to direct-to-consumer migration) would have an
outsized revenue impact. Seller diversification should be a strategic priority.

*(SQL: [`sql/q3_revenue_concentration.sql`](sql/q3_revenue_concentration.sql))*

---

## 4. The retention crisis: 97% of customers never return

![Retention](charts/02_repeat_rate.png)

Of 93,104 unique customers in the analysis window, only **2,789 (3.0%) placed
more than one order**. The average number of orders per customer is 1.033 —
essentially one-and-done.

For context, healthy e-commerce repeat rates typically sit in the 20–40% range
over a comparable window. Olist's 3% is severe.

**Caveat:** The analysis window ends in August 2018, which introduces right-censoring —
some customers who appear as one-time buyers may have returned after the data ends.
The true repeat rate is likely modestly higher, but the qualitative finding (severe
retention shortfall) is robust.

This finding reframes the entire business problem: if Olist's 2017 growth was
fueled by new customers who didn't return, then growth was always going to plateau
once the acquisition rate matured. The plateau in 2018 isn't surprising — it's
predictable from the retention number.

*(SQL: [`sql/q4_repeat_purchase_rate.sql`](sql/q4_repeat_purchase_rate.sql))*

---

## 5. A likely cause: late deliveries are a retention assassin

![Delivery vs Reviews](charts/03_delivery_review_cliff.png)

Customer review scores degrade *gracefully* when deliveries are early or on time —
from 4.32 stars (very early) down to 4.03 (on time). Then, the moment Olist misses
its promised delivery date, scores **collapse**:

| Delivery vs. promise | Orders | Avg score | % 1-star |
|----------------------|--------|-----------|----------|
| Very early (>10d) | 56,977 | 4.32 | 6.5% |
| Early (1–10d) | 31,413 | 4.24 | 6.8% |
| On time | 1,291 | 4.03 | 8.5% |
| **Slightly late (1–7d)** | **3,611** | **2.71** | **41.4%** |
| **Very late (>7d)** | **2,795** | **1.70** | **69.7%** |

The cliff between "on time" and "slightly late" is 1.3 stars — a phase change,
not a gradient. **Customer satisfaction is driven by whether expectations were met,
not by absolute delivery time.** A 5-day delivery that beat a 7-day estimate earns
4+ stars; the same 5-day delivery that missed a 4-day estimate earns 2–3 stars.

About **6.7% of orders arrive late** (~6,400 of 96,000 in the analysis window),
generating an estimated 4,400 one-star reviews. Given the retention numbers in
Section 4, these angry customers almost certainly do not return — and their
public 1-star reviews damage future conversion as well.

*(SQL: [`sql/q5_delivery_review_relationship.sql`](sql/q5_delivery_review_relationship.sql))*

---

## Strategic Recommendations

1. **Treat late deliveries as a retention problem, not just an ops metric.**
   Closing the ~6.7% late-delivery gap is the most direct lever on the 3% repeat rate.

2. **Invest in seller diversification.** Current dependence on the top 295 sellers
   creates platform risk. Recruiting and growing mid-tier sellers reduces exposure.

3. **Build a first-purchase retention program.** With 97% of customers leaving after
   their first order, even small improvements in second-purchase rate would compound
   significantly. *(This is the focus of the follow-up project: a churn prediction
   model identifying at-risk first-time customers.)*

4. **Clean the category taxonomy.** "cool_stuff" and similar catch-all categories
   undermine product discoverability and merchandising.

---

## Limitations

- **Analysis window:** January 2017 – August 2018 (~20 months). Right-censoring
  affects the repeat rate downward.
- **Scope:** "Revenue" defined as `price + freight_value` (GMV), summed across
  delivered orders only. Canceled and other non-completed orders are excluded.
- **Causality:** Findings are correlational. The delivery-delay → review-score
  → non-return chain is the most plausible interpretation, but not formally tested.
## Interactive Dashboard

A Power BI dashboard (`olist_dashboard.pbix`) provides an interactive view of
the key findings, including KPI cards, revenue trend, top categories, and the
delivery delay → review score relationship.

![Dashboard](charts/04_powerbi_dashboard.png)

*To explore interactively, open `olist_dashboard.pbix` in Power BI Desktop.*
---

## Week 2 — Churn Prediction (ML Layer)

### The question

Week 1 surfaced a retention crisis: only ~3% of customers ever place a second order. The natural follow-up — *can we predict, at the moment of a customer's first order, whether they'll return?* If so, a retention team could flag at-risk customers early and intervene with a targeted offer.

### Problem framing

- **Target:** `churned_90d` — 1 if the customer placed no second order within 90 days of their first, else 0.
- **Population:** customers whose first delivered order fell between Jan 2017 and 19 May 2018 — early enough to observe a full 90-day window before the data ends (31 Aug 2018), avoiding right-censoring.
- **Strict no-leakage rule:** features use *only* information available at or before the first-order timestamp. No review scores, no delivery outcomes, no later-order data. The model predicts the future from what's knowable the moment the first order is placed.

### Features

~17 features engineered in a single multi-CTE DuckDB query (`ml/features/build_features.sql`), producing one row per customer across five groups:

- **Monetary** — order value (GMV), freight %, item count, distinct products, payment type, installments
- **Temporal** — day of week, hour, month, weekend flag (derived from the first-order timestamp)
- **Geographic** — customer state
- **Product** — main category (most expensive item), average weight, average photo count
- **Seller** — distinct sellers, main seller state, cross-state flag

A subtle correctness issue was caught here: `customer_unique_id` maps to multiple per-order rows with differing zip prefixes, which would fan out the join and break the one-row-per-customer invariant. State was instead carried down from the first order itself. Final feature table: **73,414 customers, verified one row each.**

### The central challenge: severe class imbalance

The target is **97.9% churned vs 2.1% retained** — a ~49:1 imbalance. This shapes every downstream decision:

- **Accuracy is meaningless.** A model that predicts "churn" for everyone scores 97.9% accurate while learning nothing.
- The evaluation focuses on the **rare retained class** using **PR-AUC** (threshold-independent, not flattered by the easy majority) and a **threshold sweep**, rather than a single accuracy number.

### Results

| Model | PR-AUC (retained) | ROC-AUC |
|---|---|---|
| Random baseline | 0.021 | 0.500 |
| Random Forest (`class_weight="balanced"`) | 0.031 | 0.591 |
| LightGBM (`class_weight="balanced"`) | 0.031 | 0.591 |

Both models sit only marginally above the random baseline, and — notably — **two unrelated algorithms converged on an identical ceiling.** Threshold tuning was explored fully: lowering the cutoff trades precision for recall (LightGBM at a 0.05 cutoff catches 88% of returners but flags 85% of all customers — precision below baseline), but no threshold produces a usefully predictive model.

### The finding

When two different model families hit the same ceiling and threshold-tuning can't lift it, the bottleneck isn't the model — **it's the signal.** First-order-moment features genuinely do not predict 90-day return.

This is not a failed model; it's a substantive, honest finding: **retention cannot be predicted from acquisition characteristics alone.** And it converges directly with the Week 1 analytics — Q5 showed review scores collapse the moment delivery runs late. Both halves of the project point to the same conclusion from opposite directions: **the retention lever lives in the *post-purchase* experience (delivery, product quality), not in who the customer is or what they first bought.**

A model that scored suspiciously well here would almost certainly be leaking post-purchase information. The leakage-free ceiling is the correct, defensible result.

### Deployment

The full pipeline is wired end to end:

- **`ml/train.py`** — stratified split, preprocessing (median imputation + one-hot for RF; native categoricals for LightGBM), training, imbalance-aware evaluation, and model persistence. Both models saved as self-describing bundles (model + feature order + categorical list + threshold) to prevent training/serving skew.
- **`api/`** — FastAPI service exposing `/predict`. Validates input with Pydantic, rebuilds the feature row in the exact trained column order, and returns a churn-risk score plus an `at_risk` flag.
- **`streamlit_app/`** — interactive UI: collects the intuitive inputs, auto-derives temporal and cross-state features, calls the API, and displays the risk score and retention recommendation.

### What this project demonstrates

- End-to-end ownership: SQL feature engineering → ML → API → UI
- Leakage-aware problem design and rigorous, imbalance-appropriate evaluation
- The judgment to **report an honest negative result** rather than chase a misleadingly high score
- Analytics and ML findings that **corroborate each other**, locating the true business lever