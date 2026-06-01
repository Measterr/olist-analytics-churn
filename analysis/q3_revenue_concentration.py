# %%
"""Q3: Revenue concentration across sellers (decile analysis)."""
from _helpers import run_sql_file

result = run_sql_file("sql/q3_revenue_concentration.sql")

print(result.to_string(index=False))

# Quick summary stats for the README
top_10pct = result.loc[result['decile'] == 1, 'pct_of_total_revenue'].iloc[0]
top_20pct = result.loc[result['decile'] <= 2, 'pct_of_total_revenue'].sum()
top_50pct = result.loc[result['decile'] <= 5, 'pct_of_total_revenue'].sum()

print(f"\nTop 10% of sellers: {top_10pct:.1f}% of revenue")
print(f"Top 20% of sellers: {top_20pct:.1f}% of revenue")
print(f"Top 50% of sellers: {top_50pct:.1f}% of revenue")