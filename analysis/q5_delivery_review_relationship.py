# %%
"""Q5: Relationship between delivery delay and review score."""
from _helpers import run_sql_file

result = run_sql_file("sql/q5_delivery_review_relationship.sql")

print(result.to_string(index=False))

# Highlight the contrast
early = result.loc[result['delay_bucket'].str.startswith('2.'), 'avg_review_score'].iloc[0]
very_late = result.loc[result['delay_bucket'].str.startswith('5.'), 'avg_review_score'].iloc[0]
early_1star = result.loc[result['delay_bucket'].str.startswith('2.'), 'pct_one_star'].iloc[0]
very_late_1star = result.loc[result['delay_bucket'].str.startswith('5.'), 'pct_one_star'].iloc[0]

print(f"\nContrast: Early deliveries avg {early}/5 stars vs Very late {very_late}/5 stars")
print(f"1-star reviews: {early_1star}% (early) vs {very_late_1star}% (very late)")