# %%
"""Chart 2: One-time vs repeat customers (visualizes Q4 findings)."""
import matplotlib.pyplot as plt
from _helpers import run_sql_file, setup_chart_style

setup_chart_style()

# Reuse Q4 SQL — already returns the summary stats we need
result = run_sql_file("sql/q4_repeat_purchase_rate.sql")
row = result.iloc[0]  # single-row result

one_time = row['one_time_customers']
repeat = row['repeat_customers']
total = row['total_customers']

fig, ax = plt.subplots(figsize=(8, 6))
categories = ['One-time customers', 'Repeat customers (2+ orders)']
counts = [one_time, repeat]
colors = ['#A23B72', '#2E86AB']

bars = ax.bar(categories, counts, color=colors, width=0.6)

# Annotate each bar with count and percentage
for bar, count in zip(bars, counts):
    pct = count / total * 100
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1500,
            f'{count:,}\n({pct:.1f}%)',
            ha='center', va='bottom', fontsize=12, fontweight='bold')

ax.set_title('Olist Customer Retention: 97% Order Only Once')
ax.set_ylabel('Number of customers')
ax.set_ylim(0, one_time * 1.15)  # headroom for annotations

plt.savefig('charts/02_repeat_rate.png')
plt.show()
print("Saved: charts/02_repeat_rate.png")