"""Shared helpers for analysis scripts."""
import duckdb
from pathlib import Path


def run_sql_file(sql_path: str):
    """Read a .sql file and run it via DuckDB, returning a pandas DataFrame."""
    query = Path(sql_path).read_text()
    return duckdb.sql(query).df()
import matplotlib.pyplot as plt


def setup_chart_style():
    """Consistent styling for all project charts."""
    plt.rcParams.update({
        'figure.figsize': (10, 6),
        'figure.dpi': 100,
        'savefig.dpi': 150,
        'savefig.bbox': 'tight',
        'font.size': 11,
        'axes.titlesize': 14,
        'axes.titleweight': 'bold',
        'axes.labelsize': 11,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'axes.grid': True,
        'grid.alpha': 0.3,
    })