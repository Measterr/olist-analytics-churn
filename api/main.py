from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import joblib
import pandas as pd

app = FastAPI(title="Olist Churn Risk API")

# Load the model bundle ONCE at startup, not per-request.
# Loading is slow (disk + deserialize); doing it per-request would make every
# prediction sluggish. At module level it loads once when uvicorn boots.
BUNDLE = joblib.load("ml/models/churn_model_lgb.joblib")
MODEL = BUNDLE["model"]
FEATURE_COLUMNS = BUNDLE["feature_columns"]
CATEGORICAL_COLUMNS = BUNDLE["categorical_columns"]
NEEDS_CATEGORY = BUNDLE["needs_category_dtype"]
THRESHOLD_RETAINED = BUNDLE["threshold"]          # 0.30 on P(retained)
CHURN_FLAG_CUTOFF = 1 - THRESHOLD_RETAINED        # → 0.70 on P(churn)

# The input contract: exactly the 17 features the model was trained on.
# Pydantic validates incoming JSON against these types automatically — if a
# request is missing a field or sends a string where a number belongs, the
# client gets a clear 422 error instead of a cryptic crash deep in the model.
class CustomerFeatures(BaseModel):
    first_order_value: float
    first_order_freight_pct: float
    first_order_item_count: int
    first_order_distinct_products: int
    payment_type: str
    payment_installments: int
    purchase_dow: int
    purchase_hour: int
    purchase_month: int
    is_weekend: int
    customer_state: str
    first_order_main_category: str
    avg_product_weight_g: Optional[float] = None    # nullable: model handles it
    avg_product_photos_qty: Optional[float] = None  # nullable: model handles it
    first_order_distinct_sellers: int
    main_seller_state: str
    is_cross_state: int

@app.get("/")
def health():
    return {"status": "ok", "model": BUNDLE["model_type"], "churn_flag_cutoff": CHURN_FLAG_CUTOFF}
class PredictionResponse(BaseModel):
    churn_risk: float       # P(churn) — high = likely to leave
    at_risk: bool           # True if churn_risk crosses the cutoff
    cutoff: float           # the threshold used, returned for transparency

@app.post("/predict", response_model=PredictionResponse)
def predict(customer: CustomerFeatures):
    # Step 1: turn the validated input into a one-row DataFrame.
    # The model was trained on a DataFrame, so it expects one back.
    row = pd.DataFrame([customer.model_dump()])

    # Step 2: enforce the EXACT column order the model was trained on.
    # This is the single most important line. A model doesn't know column
    # NAMES at predict time — it maps by POSITION. If JSON arrives with keys
    # in a different order (which is legal in JSON), reordering here guarantees
    # column 5 is still payment_type, not purchase_hour. Silent corruption otherwise.
    row = row[FEATURE_COLUMNS]

    # Step 3: cast categoricals if this bundle needs it (LightGBM does, RF doesn't).
    # The bundle's flag drives this, so the same code serves either model.
    if NEEDS_CATEGORY:
        for col in CATEGORICAL_COLUMNS:
            row[col] = row[col].astype("category")

    # Step 4: P(churn) is column 1 (class label 1 = churned).
    churn_risk = float(MODEL.predict_proba(row)[0, 1])

    return PredictionResponse(
        churn_risk=round(churn_risk, 4),
        at_risk=churn_risk >= CHURN_FLAG_CUTOFF,
        cutoff=CHURN_FLAG_CUTOFF,
    )