"""Shared figure style: one palette in fixed order, thin marks, recessive axes, light surface."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SERIES = ["#1f3a5f", "#8c8c8c", "#a4452c", "#3d3d3d", "#7f9bb8", "#6b7a3a"]  # restrained: navy, grey, brick, ...; fixed order
INK, MUTED, GRID, SURFACE = "#111111", "#555555", "#e6e6e6", "#ffffff"
CRITICAL = "#a4452c"


def style():
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "text.color": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "legend.frameon": False, "lines.linewidth": 2, "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
        "figure.dpi": 150, "axes.axisbelow": True,
    })


def hour_axis(ax):
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("Hour of day (local)")


def step_hours(ax, y, **kw):
    """Draw 24 hourly values as a step line across each full hour."""
    ax.step(list(range(25)), list(y) + [y[-1]], where="post", **kw)


def save(fig, path_png):
    """Save a figure twice: PNG (300 dpi, for previews and slides) and PDF (vector, used by the report)."""
    fig.savefig(path_png, dpi=300)
    fig.savefig(path_png[:-4] + ".pdf")
