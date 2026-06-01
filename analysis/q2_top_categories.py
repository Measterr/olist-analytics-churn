# %%
"""Q2: Top product categories by revenue."""
from _helpers import run_sql_file

result = run_sql_file("sql/q2_top_categories.sql")

print(f"Rows returned: {len(result)}")
print(result.to_string(index=False))
print(f"\nTop 15 categories account for "
      f"{result['pct_of_total_revenue'].sum():.1f}% of total revenue")