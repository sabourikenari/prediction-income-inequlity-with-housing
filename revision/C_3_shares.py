"""National household income shares and changes in mean income by decile."""
import numpy as np
from matplotlib.ticker import PercentFormatter
from A_1_inputs import YEARS
from B_2_analysis import THRESHOLDS, bottom_forty
from C_2_distributions import plt, save


def quintiles(rows, cleaned=False):
    """Final cell 100. Draw the survey bars to the right of each corrected bar."""
    years = np.array(list(YEARS))
    fig, ax = plt.subplots(figsize=(16, 9))
    labels = ["lowest quintile", "second quintile", "third quintile",
              "fourth quintile", "highest quintile"]
    for field, offset in [("survey", .225), ("cleaned" if cleaned else "iran", -.225)]:
        values = np.array([getattr(rows[y], field)["quintiles"] for y in years])
        base = np.zeros(len(years))
        for j, color in enumerate(["blue", "green", "yellow", "pink", "gray"]):
            ax.bar(years+offset, values[:, j], color=color, width=.45, bottom=base,
                   label=labels[j] if offset < 0 else "")
            base += values[:, j]
        for year, heights in zip(years, values):
            for j, mid in enumerate(heights.cumsum() - heights/2):
                ax.text(year+offset-.075, mid, int(np.rint(heights[j])),
                        color="black" if j in (2, 3) else "white")
    ax.set_xlabel("year", fontsize=16, labelpad=10)
    ax.set_ylabel("Income share by quintile for Iran", fontsize=16, labelpad=10)
    ax.set(xticks=years, xlim=(2009.4, 2019.6), ylim=(0, 120), yticks=range(0, 110, 20))
    ax.tick_params(labelsize=14, labelright=True)
    ax.legend(loc="upper center", edgecolor="w", prop={"size": 14}, ncol=5,
              handlelength=2.2, bbox_to_anchor=(.5, -.13))
    for year in years:
        ax.text(year-.33, 102, "estimated", rotation=90, size=14)
        ax.text(year+.13, 102, "survey", rotation=90, size=14)
    suffix = "robustness_data_cleaning" if cleaned else "Iran_new"
    save(fig, f"Income_shares_by_quintile2_{suffix}")


def top_shares(rows):
    """Pareto cell 103. Keep the original marker, line and legend sequence."""
    for p, limits in [(1, (2, 20)), (5, (10, 35))]:
        key = f"top{p}"
        fig, ax = plt.subplots(figsize=(9, 6))
        style = dict(linewidth=1.5, markersize=8, alpha=.8)
        for threshold, symbol in zip(THRESHOLDS, "sodD"):
            ax.plot(YEARS, [rows[y].alternatives[threshold][key] for y in YEARS],
                    label=f"threshold = {threshold}", marker=symbol, **style)
        ax.plot(YEARS, [rows[y].parametric[key] for y in YEARS], label="Parametric Approach",
                marker="X", linestyle="dashed", **style)
        ax.plot(YEARS, [rows[y].survey[key] for y in YEARS], color=(0, .8, .5, .8),
                marker="s", label="survey", **style)
        ax.grid(axis="y", alpha=.4)
        ax.set_xlabel("Year", fontsize=16, labelpad=10)
        ax.set_ylabel(f"Top {p}% income share", fontsize=16, labelpad=10)
        ax.set(xticks=list(YEARS), ylim=limits)
        ax.tick_params(labelsize=13)
        ax.legend(loc="best", edgecolor="gray", prop={"size": 10}, handlelength=2.2, ncol=2)
        save(fig, f"Income_shares_by_{p}percent_Iran_new")


def bottom_forty_panels(rows):
    """Figure A.9. Compare each year's benchmark with its own HEIS distribution."""
    data = bottom_forty(rows)
    blue, rust = "#114974", "#B24A16"

    def panel(ylabel):
        fig, ax = plt.subplots(figsize=(7.1, 3.15))
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#67737b")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce1e4", lw=.65)
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.set_ylabel(ylabel, labelpad=8)
        return fig, ax

    with plt.rc_context({"font.family": "DejaVu Serif", "font.size": 10, "pdf.fonttype": 42}):
        fig, ax = panel("Share of national income")
        ax.plot(YEARS, data["survey"], color=blue, marker="o", mfc="white", label="HEIS")
        ax.plot(YEARS, data["corrected"], color=rust, ls="--", marker="s", ms=5,
                label="Corrected")
        ax.set(xticks=list(YEARS), yticks=range(14, 20), ylim=(13.7, 19.3))
        ax.legend(loc="upper right", frameon=False)
        save(fig, "bottom40_share_Iran")

        fig, ax = panel("Change relative to HEIS")
        deciles = np.arange(1, 11)
        changes = data["deciles"].mean(axis=0)
        bars = ax.bar(deciles, changes, width=.68, color=blue)
        ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=9, color=blue)
        overall = data["national"].mean()
        ax.axhline(overall, color=rust, ls="--", lw=1.3)
        ax.text(.8, overall+1.3, f"All households  {overall:.2f}%", color=rust, va="bottom")
        ax.set(xticks=deciles, xlim=(.35, 10.65), xlabel="Household income decile",
               yticks=range(0, 41, 10), ylim=(0, max(44, 1.12*max(changes))))
        save(fig, "mean_income_change_by_decile_Iran")
