# %% Settings and paths
"""HEIS housing coverage by household income rank, Tehran Province, 2010–2019.

Run the cells in order in VS Code, or run this file with Python. For each
income group g, compare Pr(X >= tau_x | Y in g) with Pr(Y in g | X < tau_x).
The latter is the probability mass of the group among low-rent households.
"""

from pathlib import Path
import sys

import matplotlib as mpl
import numpy as np
import pandas as pd

IN_NOTEBOOK = "ipykernel" in sys.modules
if not IN_NOTEBOOK:
    mpl.use("Agg")  # Save figures without opening windows in a terminal run.
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

DATA_FILE = Path("Data/HIES/HIES(89-98)AggregateNEW.csv")
here = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
for root in (here, *here.parents):
    if (root / DATA_FILE).is_file():
        break
else:
    raise FileNotFoundError(f"Could not find {DATA_FILE} under {here} or its parents.")

OUT = root / "prediction-income-inequlity-with-housing" / "revision" / "coverage"
OUT.mkdir(parents=True, exist_ok=True)
HOUSING_PERCENTILES = (80, 85, 90, 95)
BENCHMARK = 90
BIN_WIDTHS = (1, 2, 4)
PAPER_WIDTH = 2
# Each pair specifies the annual rent cutoff and the width of the income groups.
DISTRIBUTION_PLOTS = ((90, 1), (80, 1), (80, 2))


# %% Read the survey sample used for the notebook's coverage figure
# Province 23 is Tehran. Daramad is total household income and rent includes
# imputed rent for owners. Use household weights without multiplying by size.
columns = ["year", "province", "Daramad", "rent", "weight"]
heis = pd.read_csv(root / DATA_FILE, usecols=columns)
heis = heis.loc[heis["province"].eq(23) & heis["year"].between(89, 98)].copy()
heis["year"] += 1921  # 89 denotes 1389 in the HEIS file, labelled 2010 in the paper.
n_raw = len(heis)
heis = heis.dropna(subset=["Daramad", "rent", "weight"])
heis = heis.loc[(heis["Daramad"] != 0) & (heis["weight"] > 0)].copy()
print(f"Tehran HEIS: {len(heis):,} of {n_raw:,} households retained.")


# %% Compute income ranks and housing thresholds separately for each year
def weighted_cutoffs(wave, variable, percentiles):
    """First observed value where cumulative household weight reaches p%."""
    ordered = wave.sort_values(variable)
    cumulative = ordered["weight"].cumsum().to_numpy()
    targets = np.asarray(percentiles) / 100 * cumulative[-1]
    return ordered[variable].to_numpy()[np.searchsorted(cumulative, targets)]


# Deflation by a common annual CPI leaves all within-year ranks unchanged.
# Group j contains incomes (Q_{j-1}, Q_j], with the minimum in group 1.
# Keep equal incomes together. Group > p then means exactly Y > Q_p.
annual = []
heis["income_pctile"] = 0
for year, wave in heis.groupby("year"):
    income_cuts = weighted_cutoffs(wave, "Daramad", range(1, 100))
    heis.loc[wave.index, "income_pctile"] = (
        np.searchsorted(income_cuts, wave["Daramad"], side="left") + 1
    )
    rents = weighted_cutoffs(wave, "rent", HOUSING_PERCENTILES)
    annual.append({"year": year, "n": len(wave), **dict(zip(HOUSING_PERCENTILES, rents))})

cutoffs = pd.DataFrame(annual).set_index("year")
for p in HOUSING_PERCENTILES:
    heis[f"tau_x_{p}"] = heis["year"].map(cutoffs[p])
cutoffs.rename(columns={p: f"rent_p{p}" for p in HOUSING_PERCENTILES}).to_csv(
    OUT / "annual_housing_cutoffs.csv"
)
print(cutoffs.to_string())


# %% Housing coverage and the income distribution below the housing cutoff
def housing_shares(group, housing_p):
    """Include all ties at the rent cutoff in the high-rent group."""
    x = group["rent"]
    tau_x = group[f"tau_x_{housing_p}"]
    w = group["weight"]
    return {
        "n": len(group),
        "weight_sum": w.sum(),
        "below_weight": w[x < tau_x].sum(),
        "at_or_above_pct": 100 * np.average(x >= tau_x, weights=w),
        "below_pct": 100 * np.average(x < tau_x, weights=w),
        # Retain the original R2.M6 measure in the tables for comparison.
        "at_or_below_pct": 100 * np.average(x <= tau_x, weights=w),
    }


def income_groups(housing_p, width):
    """Use income ranks in the full HEIS sample, including both rent groups."""
    lower = ((heis["income_pctile"] - 1) // width) * width
    rows = []
    for lo, group in heis.groupby(lower):
        rows.append({
            "housing_cutoff_p": housing_p,
            "width": width,
            "lower": lo,
            "upper": lo + width,
            "midpoint": lo + width / 2,
            **housing_shares(group, housing_p),
        })

    bins = pd.DataFrame(rows)
    # Pool survey weights across years. Here the denominator is ALL households
    # with X < tau_x. Each 2% group receives the mass of its two constituent bins.
    low_total = bins["below_weight"].sum()
    bins["income_bin_given_below_pct"] = 100 * bins["below_weight"] / low_total
    assert len(bins) == 100 // width and bins["n"].sum() == len(heis)
    np.testing.assert_allclose(bins["income_bin_given_below_pct"].sum(), 100)
    np.testing.assert_allclose(bins["at_or_above_pct"] + bins["below_pct"], 100)
    return bins


specs = {(BENCHMARK, width) for width in BIN_WIDTHS} | set(DISTRIBUTION_PLOTS)
groups = {(p, width): income_groups(p, width) for p, width in sorted(specs)}
by_bin = pd.concat(groups.values(), ignore_index=True)
by_bin.to_csv(OUT / "income_bins.csv", index=False)

# A descriptive check on fluctuations in the upper fifth of the distribution.
# A wider group also averages across more of the income gradient.
for width in BIN_WIDTHS:
    bins = groups[BENCHMARK, width]
    top = bins.loc[bins["lower"] >= 80, "at_or_above_pct"]
    print(f"Width {width}, above P80: {len(top)} bins, "
          f"largest downward step {max(0, -top.diff().min()):.2f} percentage points.")


# %% Coverage among all households above each income cutoff
rows = []
for income_p in range(1, 100):
    tail = heis.loc[heis["income_pctile"] > income_p]
    for housing_p in HOUSING_PERCENTILES:
        rows.append({
            "income_cutoff_p": income_p,
            "housing_cutoff_p": housing_p,
            **housing_shares(tail, housing_p),
        })

by_cutoff = pd.DataFrame(rows)
by_cutoff.to_csv(OUT / "income_cutoffs.csv", index=False)
benchmark = by_cutoff[by_cutoff["housing_cutoff_p"] == BENCHMARK]
selected = benchmark["income_cutoff_p"].isin([80, 90, 95, 98, 99])
print(benchmark[selected].round(2).to_string(index=False))


# %% Plot settings and export helpers
STYLE = {
    "font.family": "DejaVu Serif",
    "mathtext.fontset": "dejavuserif",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#67737b",
    "axes.labelpad": 7,
    "axes.titlepad": 10,
    "axes.titlesize": 11,
    "legend.framealpha": 1,
    "legend.edgecolor": "none",
    "pdf.fonttype": 42,
}
BLUE, RUST, GRAY = "#114974", "#B24A16", "#7A8791"
BIN_STYLES = {
    1: dict(color=GRAY, marker=".", ms=4, lw=0.9),
    2: dict(color=BLUE, marker="o", ms=3.5, lw=1.8),
    4: dict(color=RUST, marker="s", ms=3.7, mfc="white", lw=1.3, ls="--"),
}
SOURCE = "HEIS, Tehran Province, 2010–2019"
THRESHOLD = rf"$\tau_x$ is the annual weighted {BENCHMARK}th percentile of paid or imputed rent."
BIN_LABEL = r"Share of households with rent $\geq \tau_x$"


def format_axis(ax, xlabel, ylabel, ticks):
    # Leave room for the markers at 0% and 100%.
    ax.set(xlabel=xlabel, ylabel=ylabel, xticks=ticks, xlim=(ticks[0], ticks[-1]),
           yticks=range(0, 101, 20), ylim=(-3, 103))
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DCE1E4", lw=0.65)


def income_axis(ax, width, ylabel, ticks=range(0, 101, 10)):
    """Keep groups at their midpoints on a common 0–100 income rank scale."""
    if width == 1:
        xlabel = "Household income percentile"
    elif width is None:  # Mixed widths in the comparison figure
        xlabel = "Household income rank"
    else:
        xlabel = f"Household income rank ({width}% groups)"
    format_axis(ax, xlabel, ylabel, ticks)
    if width != 1:
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))


def save_figure(fig, name, note):
    """Keep the vector PDF ready for a LaTeX caption. Label the PNG preview."""
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    fig.text(0.5, -0.035, note, ha="center", va="top", fontsize=8, color="#414D54")
    fig.savefig(OUT / f"{name}.png", dpi=250, bbox_inches="tight", pad_inches=0.15)
    if IN_NOTEBOOK:
        plt.show()
    plt.close(fig)


# %% Main figure for the paper, with each estimate plotted at its bin midpoint
with plt.rc_context(STYLE):
    fig, ax = plt.subplots(figsize=(6.6, 3.9), layout="constrained")
    bins = groups[BENCHMARK, PAPER_WIDTH]
    ax.plot(bins["midpoint"], bins["at_or_above_pct"], color=BLUE, lw=1.6, marker="o", ms=3.5)
    income_axis(ax, PAPER_WIDTH, BIN_LABEL)
    last = bins.iloc[-1]
    ax.annotate(f'{last["at_or_above_pct"]:.1f}% in the top {PAPER_WIDTH}%',
                xy=(last["midpoint"], last["at_or_above_pct"]), xytext=(-34, 0),
                textcoords="offset points", ha="right", va="center", color=BLUE,
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=0.8, shrinkB=5))
    save_figure(fig, f"income_bins_{PAPER_WIDTH}pp",
                f"{SOURCE}. Each group spans {PAPER_WIDTH}% of the income distribution.\n{THRESHOLD}")


# %% Compare all three group widths on the same scales
with plt.rc_context(STYLE):
    fig, axes = plt.subplots(1, 2, figsize=(9.3, 3.9), layout="constrained")
    for ax, start, step, title in [
        (axes[0], 0, 20, "(a) Full income distribution"),
        (axes[1], 80, 5, "(b) Top 20% of households by income"),
    ]:
        for width in BIN_WIDTHS:
            bins = groups[BENCHMARK, width]
            bins = bins[bins["lower"] >= start]
            ax.plot(bins["midpoint"], bins["at_or_above_pct"], label=f"{width}%",
                    **BIN_STYLES[width])
        ylabel = BIN_LABEL if start == 0 else ""
        income_axis(ax, None, ylabel, range(start, 101, step))
        ax.set_title(title)
    axes[0].legend(title="Income group size", loc="upper left", borderaxespad=1.2,
                   alignment="left", fontsize=9)
    save_figure(fig, "bin_width_comparison", f"{SOURCE}. {THRESHOLD}")


# %% Pr(X >= tau_x | Y > tau_y) for alternative housing cutoffs
with plt.rc_context(STYLE):
    fig, ax = plt.subplots(figsize=(6.6, 3.9), layout="constrained")
    styles = {80: (GRAY, ":", "s"), 85: ("#227669", "-.", "^"),
              90: (BLUE, "-", "o"), 95: (RUST, "--", "D")}
    for p in reversed(HOUSING_PERCENTILES):
        curve = by_cutoff[(by_cutoff["housing_cutoff_p"] == p) &
                          (by_cutoff["income_cutoff_p"] >= 80)]
        color, ls, marker = styles[p]
        ax.plot(curve["income_cutoff_p"], curve["at_or_above_pct"], label=f"P{p}",
                lw=2 if p == BENCHMARK else 1.4, color=color, ls=ls, marker=marker, ms=3.4)
    format_axis(ax, r"Household income cutoff $\tau_y$ (percentile)",
                r"Share with rent $\geq \tau_x$ given income $> \tau_y$",
                [80, 85, 90, 95, 99])
    ax.set_xlim(79.7, 99.3)
    ax.legend(title=r"Housing cutoff $\tau_x$", ncols=2, loc="lower right", fontsize=9)
    save_figure(fig, "income_cutoffs",
                f"{SOURCE}. Both cutoffs use annual survey-weighted percentiles.\n"
                "Housing expenditure includes paid or imputed rent.")


# %% Compare housing coverage with the income distribution for X < tau_x
def plot_income_distribution(housing_p, width):
    """Plot two conditional shares, each measured as a percentage."""
    bins = groups[housing_p, width]
    fig, left = plt.subplots(figsize=(7.3, 4.3), layout="constrained")
    right = left.twinx()
    left.set_title(rf"Rent threshold $\tau_x$ at the {housing_p}th percentile")
    income_axis(left, width, r"Share of income group $g$ with rent $\geq \tau_x$")
    coverage, = left.plot(
        bins["midpoint"], bins["at_or_above_pct"], color=BLUE, lw=1.6,
        marker="o", ms=2.2 if width == 1 else 3.2,
        label=r"$\Pr(X\geq\tau_x \mid Y\in g)$  (left)",
    )
    distribution, = right.plot(
        bins["midpoint"], bins["income_bin_given_below_pct"], color=RUST, lw=1.4,
        ls="--", marker="s", mfc="white", ms=2.2 if width == 1 else 3.2,
        label=r"$\Pr(Y\in g \mid X<\tau_x)$  (right)",
    )

    # Align the zeros on both axes. Double the right scale for 2% groups,
    # since a group contains twice as much of the income distribution.
    right.set_ylabel(r"Share in group $g$ among those with rent $<\tau_x$")
    scale = 1.5 * width / 100
    right.set_yticks(left.get_yticks() * scale)
    right.set_ylim(np.asarray(left.get_ylim()) * scale)
    right.yaxis.set_major_formatter(PercentFormatter(100, decimals=1))
    right.spines["left"].set_visible(False)
    right.spines["right"].set_visible(True)
    for ax, side, color in [(left, "left", BLUE), (right, "right", RUST)]:
        ax.tick_params(axis="y", colors=color)
        ax.yaxis.label.set_color(color)
        ax.spines[side].set_color(color)
    left.legend(handles=[coverage, distribution], loc="center left",
                bbox_to_anchor=(0.04, 0.50), handlelength=3, labelspacing=0.85)
    save_figure(fig, f"income_distribution_p{housing_p}_{width}pp",
                f"{SOURCE}. Income ranks and rent thresholds use annual survey weights.\n"
                r"$X$ is paid or imputed rent and $Y$ is household income. "
                "The dashed series sums to 100%.")


# %% P90 and P80 rent cutoffs with 1% groups, then P80 with 2% groups
with plt.rc_context(STYLE):
    for housing_p, width in DISTRIBUTION_PLOTS:
        plot_income_distribution(housing_p, width)

print(f"Results saved in {OUT}")
