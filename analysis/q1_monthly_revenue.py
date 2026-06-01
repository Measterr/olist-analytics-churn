# %%
"""Q1: Monthly revenue trend."""
from _helpers import run_sql_file

result = run_sql_file("sql/q1_monthly_revenue.sql")

print(f"Rows returned: {len(result)}")
print(result.to_string(index=False))