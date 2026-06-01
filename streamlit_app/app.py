import streamlit as st
import datetime

st.set_page_config(page_title="Olist Churn Risk", page_icon="🛒", layout="centered")

st.title("🛒 Customer Churn Risk Scorer")
st.caption(
    "Scores a new customer's risk of *not returning within 90 days*, "
    "using only information available at their first order."
)

# --- The 6 intuitive fields, as friendly widgets ---
st.subheader("First order details")

col1, col2 = st.columns(2)
with col1:
    first_order_value = st.number_input(
        "Order value (R$)", min_value=0.0, value=105.0, step=10.0,
        help="Total paid: items + freight (GMV)."
    )
    payment_type = st.selectbox(
        "Payment type",
        ["credit_card", "boleto", "voucher", "debit_card"],
    )
    payment_installments = st.slider("Installments", 1, 24, 3)

with col2:
    first_order_item_count = st.number_input(
        "Number of items", min_value=1, value=1, step=1
    )
    customer_state = st.selectbox(
        "Customer state",
        ["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "DF", "GO", "ES", "Other"],
        help="Brazilian state. SP = São Paulo (most common).",
    )
    main_category = st.selectbox(
        "Main product category",
        ["bed_bath_table", "health_beauty", "sports_leisure",
         "computers_accessories", "furniture_decor", "housewares",
         "watches_gifts", "telephony", "auto", "toys", "other"],
    )

# Purchase date — we'll DERIVE the temporal features from this instead of
# asking the user for day-of-week / hour / month separately. Friendlier, and
# it shows we understand how those features are constructed.
st.subheader("When was the order placed?")
purchase_date = st.date_input("Purchase date", value=datetime.date(2018, 5, 1))
purchase_hour = st.slider("Hour of day", 0, 23, 15)

# --- Advanced fields, defaulted and tucked away ---
with st.expander("Advanced (optional — sensible defaults applied)"):
    first_order_freight_pct = st.number_input(
        "Freight as % of order", 0.0, 1.0, 0.18, step=0.01
    )
    first_order_distinct_products = st.number_input(
        "Distinct products", min_value=1, value=1, step=1
    )
    first_order_distinct_sellers = st.number_input(
        "Distinct sellers", min_value=1, value=1, step=1
    )
    avg_product_weight_g = st.number_input(
        "Avg product weight (g)", min_value=0.0, value=700.0, step=50.0
    )
    avg_product_photos_qty = st.number_input(
        "Avg product photos", min_value=0.0, value=2.0, step=1.0
    )
    main_seller_state = st.selectbox(
        "Main seller state",
        ["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "DF", "GO", "ES", "Other"],
        index=0,
    )

# --- Derive the fields we DON'T ask for directly ---
# purchase_dow: Python's weekday() is Mon=0..Sun=6; the dataset's EXTRACT(DOW)
# is Sun=0..Sat=6. Convert so it matches what the model trained on.
py_weekday = purchase_date.weekday()              # Mon=0..Sun=6
purchase_dow = (py_weekday + 1) % 7               # → Sun=0..Sat=6
is_weekend = 1 if purchase_dow in (0, 6) else 0
purchase_month = purchase_date.month
is_cross_state = 1 if customer_state != main_seller_state else 0

# Show the user what we derived (transparency + demo polish)
st.caption(
    f"Derived → day-of-week: {purchase_dow} · weekend: {bool(is_weekend)} · "
    f"month: {purchase_month} · cross-state: {bool(is_cross_state)}"
)

predict_clicked = st.button("Score churn risk", type="primary")
import requests

API_URL = "http://127.0.0.1:8000/predict"

if predict_clicked:
    # Assemble the payload — every one of the 17 fields the API expects,
    # mixing the widgets the user set with the values we derived above.
    payload = {
        "first_order_value": first_order_value,
        "first_order_freight_pct": first_order_freight_pct,
        "first_order_item_count": first_order_item_count,
        "first_order_distinct_products": first_order_distinct_products,
        "payment_type": payment_type,
        "payment_installments": payment_installments,
        "purchase_dow": purchase_dow,
        "purchase_hour": purchase_hour,
        "purchase_month": purchase_month,
        "is_weekend": is_weekend,
        "customer_state": customer_state,
        "first_order_main_category": main_category,
        "avg_product_weight_g": avg_product_weight_g,
        "avg_product_photos_qty": avg_product_photos_qty,
        "first_order_distinct_sellers": first_order_distinct_sellers,
        "main_seller_state": main_seller_state,
        "is_cross_state": is_cross_state,
    }

    try:
        resp = requests.post(API_URL, json=payload, timeout=10)
        resp.raise_for_status()
        result = resp.json()

        risk = result["churn_risk"]
        at_risk = result["at_risk"]

        # --- Display ---
        st.divider()
        st.metric("Churn risk", f"{risk:.1%}")
        st.progress(risk)

        if at_risk:
            st.error(
                f"⚠️ **At risk** — this customer is unlikely to return within 90 days "
                f"(risk {risk:.1%} ≥ cutoff {result['cutoff']:.0%}). "
                "Candidate for a retention offer."
            )
        else:
            st.success(
                f"✅ **Lower risk** — relatively likely to return "
                f"(risk {risk:.1%} < cutoff {result['cutoff']:.0%})."
            )

        with st.expander("Raw API response"):
            st.json(result)

    except requests.exceptions.ConnectionError:
        st.warning(
            "Couldn't reach the API. Is the FastAPI server running? "
            "Start it with: `uvicorn api.main:app --reload`"
        )
    except Exception as e:
        st.error(f"Something went wrong: {e}")