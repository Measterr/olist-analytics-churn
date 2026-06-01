# %%
"""Q4: Repeat purchase rate."""
from _helpers import run_sql_file

result = run_sql_file("sql/q4_repeat_purchase_rate.sql")

# This query returns a single row — transpose for readability
print(result.T.to_string(header=False))