# %%
"""Chart 3: The delivery delay → review score cliff (visualizes Q5 findings)."""
import matplotlib.pyplot as plt
from _helpers import run_sql_file, setup_chart_style

setup_chart_style()

result = run_sql_file("sql/q5_delivery_review_relationship.sql")

# Strip the "1. ", "2. " prefixes for display — they were just for sorting
result['bucket_label'] = result['delay_bucket'].str.replace(r'^\d+\.\s', '', regex=True)

fig, ax1 = plt.subplots(figsize=(11, 6))

# Bar chart: avg review score
bar_colors = ['#2E86AB', '#2E86AB', '#888888', '#E07A5F', '#A23B72']
bars = ax1.bar(result['bucket_label'], result['avg_review_score'],
               color=bar_colors, width=0.6, alpha=0.85,
               label='Avg review score')

# Annotate each bar with its value
for bar, val in zip(bars, result['avg_review_score']):
    ax1.text(bar.get_x() + bar.get_width() / 2,
             bar.get_height() + 0.1,
             f'{val:.2f}',
             ha='center', va='bottom', fontsize=11, fontweight='bold')

ax1.set_ylabel('Average review score (1–5 stars)', color='#333333')
ax1.set_ylim(0, 5.5)
ax1.set_xlabel('Delivery delay bucket')

# Second axis: % 1-star reviews
ax2 = ax1.twinx()
ax2.plot(result['bucket_label'], result['pct_one_star'],
         marker='o', linewidth=2.5, color='#C73E1D',
         label='% 1-star reviews')

for x, val in enumerate(result['pct_one_star']):
    ax2.text(x, val + 3, f'{val:.0f}%',
             ha='center', va='bottom', fontsize=10,
             color='#C73E1D', fontweight='bold')

ax2.set_ylabel('% of 1-star reviews', color='#C73E1D')
ax2.set_ylim(0, 90)
ax2.tick_params(axis='y', labelcolor='#C73E1D')
ax2.grid(False)  # Disable grid on second axis to avoid overlap

ax1.set_title('The Delivery Promise Cliff: Reviews Collapse the Moment Olist is Late')

# Combined legend
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='lower left', framealpha=0.9)

plt.xticks(rotation=15, ha='right')
plt.savefig('charts/03_delivery_review_cliff.png')
plt.show()
print("Saved: charts/03_delivery_review_cliff.png")