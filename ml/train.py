import pandas as pd
from sklearn.model_selection import train_test_split

# Load the features we saved (no need to re-run the SQL)
df = pd.read_parquet("ml/features/features.parquet")

# Separate the target from the features.
# X = everything we predict FROM, y = the thing we predict.
# We also drop customer_unique_id: it's an identifier, not a feature —
# letting the model see it would be like memorizing names instead of learning patterns.
y = df["churned_90d"]
X = df.drop(columns=["churned_90d", "customer_unique_id"])

# The split. Two things matter here:
#   stratify=y  → keeps the 98/2 ratio identical in train AND test.
#                 Without it, random chance could hand the test set far fewer
#                 than 2% positives — or even zero — making evaluation meaningless.
#   random_state → fixes the shuffle so the split is reproducible run-to-run.
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    stratify=y,
    random_state=42,
)

# Confirm the stratification held
print("Train:", X_train.shape, "| churn rate:", round(y_train.mean(), 4))
print("Test: ", X_test.shape, "| churn rate:", round(y_test.mean(), 4))
print("Test positives (retained, class 0):", (y_test == 0).sum())
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestClassifier

# Identify which columns get which treatment.
categorical = ["payment_type", "customer_state", "first_order_main_category", "main_seller_state"]
numeric = [c for c in X_train.columns if c not in categorical]
# Safety check: every numeric column should truly be a number.
# Catches any string column that slipped into the wrong branch.
non_numeric = [c for c in numeric if not pd.api.types.is_numeric_dtype(X_train[c])]
assert not non_numeric, f"These columns are strings but landed in numeric: {non_numeric}"
print("Numeric cols:", len(numeric), "| Categorical cols:", len(categorical))

# Numeric branch: fill the nulls (weight, photos) with the column MEDIAN.
# Median, not mean, because first_order_value etc. are right-skewed —
# a few huge orders would drag the mean up; the median is robust to that.
numeric_pipe = SimpleImputer(strategy="median")

# Categorical branch: one-hot encode.
#   handle_unknown="ignore" → if the API later sees a state/category the model
#     never trained on, it becomes all-zeros instead of crashing. Essential for serving.
#   min_frequency=50 → rare categories (a state with a handful of orders) get
#     folded into one "infrequent" bucket instead of each becoming its own noisy column.
categorical_pipe = OneHotEncoder(handle_unknown="ignore", min_frequency=50)

# Bundle them. Each branch only touches its own columns.
preprocess = ColumnTransformer([
    ("num", numeric_pipe, numeric),
    ("cat", categorical_pipe, categorical),
])

# The full model = preprocessing + classifier, as one object.
#   class_weight="balanced" → THE imbalance lever. It tells the forest to weight
#     the rare retained customers ~49x more, so it stops ignoring them.
#   n_estimators=300 → more trees = steadier predictions (diminishing returns past a point).
#   n_jobs=-1 → use all CPU cores.
model = Pipeline([
    ("preprocess", preprocess),
    ("clf", RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )),
])

# Fit on TRAIN only. The imputer learns medians from train, the encoder learns
# categories from train, the forest trains — all without ever seeing the test set.
model.fit(X_train, y_train)
print("Model trained.")
print("Features after preprocessing:", model.named_steps["preprocess"].transform(X_train).shape[1])
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, average_precision_score

# Predicted labels (0/1) for the test set
y_pred = model.predict(X_test)

# Predicted PROBABILITY of churn (class 1). We'll need the prob of the
# RETAINED class (0) for the ranking metrics below.
proba_churn = model.predict_proba(X_test)[:, 1]
proba_retained = model.predict_proba(X_test)[:, 0]

print("=== Confusion matrix (rows = actual, cols = predicted) ===")
print("        pred_0  pred_1")
cm = confusion_matrix(y_test, y_pred)
print(f"actual_0 {cm[0][0]:6d} {cm[0][1]:6d}   <- retained customers")
print(f"actual_1 {cm[1][0]:6d} {cm[1][1]:6d}   <- churned customers")
print()

print("=== Classification report ===")
# We care about class 0 (retained) — that's the rare, valuable signal.
print(classification_report(y_test, y_pred, digits=3))

print("=== Ranking metrics (threshold-independent) ===")
# PR-AUC for the RETAINED class is the headline number for imbalanced problems.
print("PR-AUC (retained):", round(average_precision_score(1 - y_test, proba_retained), 4))
print("ROC-AUC          :", round(roc_auc_score(y_test, proba_churn), 4))
print("Baseline (random) PR-AUC would be ~", round((y_test == 0).mean(), 4))
import numpy as np
from sklearn.metrics import precision_recall_curve

# proba_retained = model's P(customer is RETAINED, class 0), already computed above.
# y_retained = 1 when the customer actually was retained. This reframes the problem
# as "positive = retained" so precision/recall read naturally.
y_retained = (y_test == 0).astype(int)

precisions, recalls, thresholds = precision_recall_curve(y_retained, proba_retained)

print("threshold  precision  recall  -> of 303 retained, # caught")
for t in [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50]:
    pred_retained = (proba_retained >= t).astype(int)
    tp = int(((pred_retained == 1) & (y_retained == 1)).sum())
    flagged = int(pred_retained.sum())
    prec = tp / flagged if flagged else 0
    rec = tp / y_retained.sum()
    print(f"  {t:.2f}      {prec:.3f}     {rec:.3f}    {tp:4d} caught / {flagged} flagged")
    from lightgbm import LGBMClassifier

# LightGBM needs categoricals as pandas 'category' dtype to use them natively.
# We make explicit copies so we never mutate the original X_train / X_test —
# keeping the RF pipeline above still valid and re-runnable.
X_train_lgb = X_train.copy()
X_test_lgb = X_test.copy()
for col in categorical:                      # same 4 cols as before
    X_train_lgb[col] = X_train_lgb[col].astype("category")
    X_test_lgb[col] = X_test_lgb[col].astype("category")

# scale_pos_weight is LightGBM's imbalance knob. It's the analogue of
# class_weight="balanced": set it to (#negatives / #positives) so the rare
# class gets up-weighted. Here our "positive" in the model is still churn=1
# (the majority), so to push the model to care about the RARE retained class
# we instead weight via is_unbalance OR target the minority directly.
#
# Cleaner approach: keep churn=1 as the label but let LightGBM auto-balance.
neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
print(f"Train: {pos} churned (1), {neg} retained (0)")

lgb = LGBMClassifier(
    n_estimators=400,
    learning_rate=0.05,
    num_leaves=31,
    class_weight="balanced",   # same idea as RF: up-weight the rare class
    random_state=42,
    n_jobs=-1,
    verbose=-1,                # silence LightGBM's per-iteration chatter
)

lgb.fit(X_train_lgb, y_train, categorical_feature=categorical)
print("LightGBM trained.")

# --- Same evaluation, so the two models are judged identically ---
proba_retained_lgb = lgb.predict_proba(X_test_lgb)[:, 0]
proba_churn_lgb = lgb.predict_proba(X_test_lgb)[:, 1]

print("PR-AUC (retained):", round(average_precision_score(1 - y_test, proba_retained_lgb), 4))
print("ROC-AUC          :", round(roc_auc_score(y_test, proba_churn_lgb), 4))

print("threshold  precision  recall  -> of 303 retained, # caught")
for t in [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50]:
    pred = (proba_retained_lgb >= t).astype(int)
    tp = int(((pred == 1) & (y_retained == 1)).sum())
    flagged = int(pred.sum())
    prec = tp / flagged if flagged else 0
    rec = tp / y_retained.sum()
    print(f"  {t:.2f}      {prec:.3f}     {rec:.3f}    {tp:4d} caught / {flagged} flagged")
    import joblib
import os

DECISION_THRESHOLD = 0.30   # expressed on P(retained); see API note later

os.makedirs("ml/models", exist_ok=True)

# --- Random Forest bundle ---
# The RF is a full Pipeline: it does its own imputation + one-hot internally,
# so it consumes the RAW columns (strings and all). No categorical dtype needed.
rf_artifact = {
    "model": model,                          # the fitted Pipeline
    "feature_columns": list(X_train.columns),
    "categorical_columns": categorical,
    "needs_category_dtype": False,           # Pipeline handles encoding itself
    "threshold": DECISION_THRESHOLD,
    "model_type": "random_forest",
}
joblib.dump(rf_artifact, "ml/models/churn_model_rf.joblib")

# --- LightGBM bundle ---
# Bare classifier: expects the 4 categorical columns as pandas 'category' dtype,
# in this exact column order. The API must rebuild inputs the same way.
lgb_artifact = {
    "model": lgb,
    "feature_columns": list(X_train_lgb.columns),
    "categorical_columns": categorical,
    "needs_category_dtype": True,            # API must cast these to 'category'
    "threshold": DECISION_THRESHOLD,
    "model_type": "lightgbm",
}
joblib.dump(lgb_artifact, "ml/models/churn_model_lgb.joblib")

print("Saved both model bundles to ml/models/:")
print(f"  churn_model_rf.joblib  ({len(rf_artifact['feature_columns'])} cols, encoding inside pipeline)")
print(f"  churn_model_lgb.joblib ({len(lgb_artifact['feature_columns'])} cols, needs category dtype)")