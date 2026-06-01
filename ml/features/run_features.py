# %%
import os
import duckdb

# WHY this guard: DuckDB resolves the 'data/...' paths inside the SQL relative
# to the current WORKING DIRECTORY — not relative to the .sql file. In VS Code's
# interactive window the cwd defaults to your workspace root (the project
# folder), which is exactly where data/ lives, so the relative paths line up.
# This assert just makes a wrong cwd fail loudly instead of with a cryptic
# DuckDB "file does not exist" error.
print("Working directory:", os.getcwd())
assert os.path.exists("data"), "Can't see data/ — run from the project root (olist-analytics/)."

# %%
# Read the SQL file and execute it
sql = open("ml/features/build_features.sql", encoding="utf-8").read()
features = duckdb.query(sql).to_df()

# The critical check: did the fan-out fix work?
print("Shape:", features.shape)
print("Rows:", len(features), "| Distinct customers:", features["customer_unique_id"].nunique())
# CHECK 1 — class balance. This is THE number that shapes the whole model.
print(features["churned_90d"].value_counts())
print()
print(features["churned_90d"].value_counts(normalize=True).round(4))

# CHECK 2 — null audit. Which features have missing values, and how many?
nulls = features.isnull().sum()
print(nulls[nulls > 0].sort_values(ascending=False))

# CHECK 3 — distributions.
import pandas as pd
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

print(features.describe().round(2))
print()
for col in ["payment_type", "customer_state", "first_order_main_category"]:
    print(f"--- {col} ({features[col].nunique()} unique) ---")
    print(features[col].value_counts().head(5))
    print()
# Save features so we don't re-run the SQL on every training run
features.to_parquet("ml/features/features.parquet", index=False)
print("Saved", len(features), "rows to ml/features/features.parquet")