# %%
"""Chart 1: Monthly revenue trend (visualizes Q1 findings)."""
import matplotlib.pyplot as plt
from _helpers import run_sql_file, setup_chart_style

setup_chart_style()

# Reuse the existing Q1 SQL — single source of truth
result = run_sql_file("sql/q1_monthly_revenue.sql")

# Convert revenue to thousands for readability
result['revenue_k'] = result['revenue'] / 1000

fig, ax = plt.subplots()
ax.plot(result['month'], result['revenue_k'],
        marker='o', linewidth=2, color='#2E86AB')

# Annotate the Black Friday spike
nov_2017 = result[result['month'] == '2017-11-01'].iloc[0]
ax.annotate('Black Friday\nspike',
            xy=(nov_2017['month'], nov_2017['revenue_k']),
            xytext=(10, 20), textcoords='offset points',
            fontsize=10, ha='left',
            arrowprops=dict(arrowstyle='->', color='gray', alpha=0.6))

ax.set_title('Olist Monthly Revenue: 9x Growth in 2017, Plateau in 2018')
ax.set_xlabel('Month')
ax.set_ylabel('Revenue (thousands BRL)')
plt.xticks(rotation=45)

plt.savefig('charts/01_revenue_trend.png')
plt.show()
print("Saved: charts/01_revenue_trend.png")