"""Save compact charts for reports; no chart is interpreted as causal evidence."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def write_charts(tables, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.facecolor": "#0b172a", "axes.facecolor": "#0b172a",
                         "axes.labelcolor": "white", "text.color": "white",
                         "xtick.color": "white", "ytick.color": "white",
                         "axes.edgecolor": "#78909c", "font.size": 10})
    for data, x, y, title, filename in [
        (tables["coverage"], "season", "matches", "Matches available by calendar year", "season_coverage.png"),
        (tables["batting_summary"].nlargest(10, "runs"), "batter", "runs", "Top batters: regulation runs", "top_batters.png"),
        (tables["bowling_summary"].nlargest(10, "wickets"), "bowler", "wickets", "Top bowlers: regulation wickets", "top_bowlers.png"),
    ]:
        fig, ax = plt.subplots(figsize=(11, 5))
        ax.bar(data[x].astype(str), data[y], color="#38b77a")
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_ylabel(y.replace("_", " ").title())
        ax.tick_params(axis="x", labelrotation=55)
        ax.grid(axis="y", alpha=0.15)
        fig.tight_layout()
        fig.savefig(directory / filename, dpi=150)
        plt.close(fig)
