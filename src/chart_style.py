"""One chart style for all notebooks, based on the Gestalt principles.

- Figure and ground: the message is blue, everything else is grey.
- Similarity: one color always means the same thing (blue = the main point,
  orange = the opposite side, grey = context).
- Proximity: values are written next to their bar or line, not in a far legend.
- Continuity: bars are sorted, and lines are used only for time or ordered values.
- Simplicity: no frame, no heavy grid, no color without a meaning.
"""
import matplotlib.pyplot as plt

BLUE = "#1456F0"
LIGHT_BLUE = "#8FB3FF"
ORANGE = "#E8590C"
GREY = "#B4BAC4"
DARK = "#1F2937"
MUTED = "#6B7280"


def use_style():
    """Call once at the top of a notebook."""
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 180,
        "savefig.bbox": "tight",
        "font.family": ["DejaVu Sans", "Tahoma"],   # Tahoma has the Persian letters
        "font.size": 10,
        "text.color": DARK,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": "#C9CED6",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 12,
        "axes.axisbelow": True,
        "grid.color": "#E7EAEE",
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": DARK,
        "legend.frameon": False,
    })


def label_bars(ax, bars, texts, pad=0.01):
    """Write a value next to the end of each horizontal bar."""
    width = ax.get_xlim()[1] - ax.get_xlim()[0]
    for bar, text in zip(bars, texts):
        x = bar.get_width()
        side = "left" if x >= 0 else "right"
        ax.text(x + (pad if x >= 0 else -pad) * width, bar.get_y() + bar.get_height() / 2,
                text, ha=side, va="center", fontsize=8.5, color=DARK,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
