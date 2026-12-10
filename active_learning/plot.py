"""Plot the learning curve of every strategy: test score against expert answers used.

Usage: python -m active_learning.plot [results files...]   (default: every .jsonl in results/)
Writes results/learning_curves.png.
"""
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # write a file, no window
import matplotlib.pyplot as plt

from active_learning.metrics import alc, load_curves

RESULTS_DIR = Path(__file__).resolve().parent / "results"
OUTPUT = RESULTS_DIR / "learning_curves.png"

# Fixed colour and marker per strategy, so a strategy looks the same in every figure.
STYLE = {
    "random": ("#257de0", "o"),
    "committee": ("#f47230", "s"),
    "farmanizer": ("#00b894", "^"),
    "self_eval": ("#f2a600", "D"),
}
TEXT, GRID = "#333333", "#e5e5e5"


def by_strategy(files):
    """{strategy: [curve per repeat]}, each curve a sorted list of (answers_used, score)."""
    curves = defaultdict(list)
    for path in files:
        for (strategy, _repeat), points in load_curves(path).items():
            curves[strategy].append(sorted(points))
    return curves


def plot(curves):
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    for strategy, runs in curves.items():
        colour, marker = STYLE.get(strategy, ("#777777", "o"))
        xs = [x for x, _ in runs[0]]
        scores = [[score for _, score in run] for run in runs]  # one row per repeat
        mean = [sum(col) / len(col) for col in zip(*scores)]
        if len(runs) > 1:  # band from the lowest to the highest repeat
            ax.fill_between(xs, [min(c) for c in zip(*scores)], [max(c) for c in zip(*scores)],
                            color=colour, alpha=0.15, linewidth=0)
        mean_alc = sum(alc(run) for run in runs) / len(runs)
        ax.plot(xs, mean, color=colour, marker=marker, markersize=6, linewidth=2,
                label=f"{strategy}  (ALC {mean_alc:.3f}, {len(runs)} repeat{'s' if len(runs) > 1 else ''})")
        ax.annotate(strategy, (xs[-1], mean[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=TEXT)

    ax.set_xlabel("Expert answers used", color=TEXT)
    ax.set_ylabel("Agreement with expert on test set", color=TEXT)
    ax.set_title("Learning curves", color=TEXT, loc="left")
    ax.set_ylim(0, 1)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=TEXT)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUTPUT)
    print("saved", OUTPUT)


if __name__ == "__main__":
    files = [Path(f) for f in sys.argv[1:]] or sorted(RESULTS_DIR.glob("*.jsonl"))
    plot(by_strategy(files))