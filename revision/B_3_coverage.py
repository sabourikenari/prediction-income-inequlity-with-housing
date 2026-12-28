"""R2.M6. Adapted from heis_housing_coverage.py, retaining only the P90 figure."""
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from C_2_distributions import plt, save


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
BLUE, RUST = "#114974", "#B24A16"


def weighted_cutoffs(wave, variable, percentiles):
    """First observed value where cumulative household weight reaches p%."""
    ordered = wave.sort_values(variable)
    cumulative = ordered["weight"].cumsum().to_numpy()
    targets = np.asarray(percentiles) / 100 * cumulative[-1]
    return ordered[variable].to_numpy()[np.searchsorted(cumulative, targets)]


def format_axis(ax, xlabel, ylabel, ticks):
    # Leave room for the markers at 0% and 100%.
    ax.set(xlabel=xlabel, ylabel=ylabel, xticks=ticks, xlim=(ticks[0], ticks[-1]),
           yticks=range(0, 101, 20), ylim=(-3, 103))
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DCE1E4", lw=0.65)


def plot_income_distribution(bins):
    """Plot two conditional shares, each measured as a percentage."""
    fig, left = plt.subplots(figsize=(7.3, 4.3), layout="constrained")
    right = left.twinx()
    left.set_title(r"Rent threshold $\tau_x$ at the 90th percentile")
    format_axis(left, "Household income percentile",
                r"Share of income group $g$ with rent $\geq \tau_x$", range(0, 101, 10))
    coverage, = left.plot(
        bins["midpoint"], bins["at_or_above_pct"], color=BLUE, lw=1.6,
        marker="o", ms=2.2,
        label=r"$\Pr(X\geq\tau_x \mid Y\in g)$  (left)",
    )
    distribution, = right.plot(
        bins["midpoint"], bins["income_bin_given_below_pct"], color=RUST, lw=1.4,
        ls="--", marker="s", mfc="white", ms=2.2,
        label=r"$\Pr(Y\in g \mid X<\tau_x)$  (right)",
    )

    # Align both zero ticks and put the right axis on a 0–1.5% scale.
    right.set_ylabel(r"Share in group $g$ among those with rent $<\tau_x$")
    scale = 1.5 / 100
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
    save(fig, "income_distribution_p90_1pp", transparent=False)


def coverage(rows):
    """Weighted within-year thresholds. Retain all income ties on the lower side."""
    samples = []
    for year, row in rows.items():
        t = row.wave.tehran.copy()
        q = weighted_cutoffs(t, "Daramad", range(1, 100))
        t["bin"] = 1 + np.searchsorted(q, t.Daramad, side="left")
        t["cutoff"] = weighted_cutoffs(t, "rent", [90])[0]
        np.testing.assert_equal(t.cutoff.iat[0], row.tail.cutoff)
        t["below"] = t.rent < t.cutoff
        t["tied"] = t.rent == t.cutoff
        samples.append(t)
    pooled = pd.concat(samples)
    low_weight = pooled.weight[pooled.below].sum()

    def proportions(g):
        below = np.average(g.below, weights=g.weight)
        tied = np.average(g.tied, weights=g.weight)
        return dict(n=len(g), below=100*below, inclusive=100*(below+tied),
                    covered=100*(1-below), above=100*(1-below-tied),
                    low_share=100*g.weight[g.below].sum()/low_weight)

    bins = pd.DataFrame([dict(midpoint=i-.5, **proportions(g)) for i, g in pooled.groupby("bin")])
    assert len(bins) == 100
    np.testing.assert_allclose(bins.low_share.sum(), 100)
    bins = bins.rename(columns={"covered": "at_or_above_pct",
                                "low_share": "income_bin_given_below_pct"})
    with plt.rc_context(STYLE):
        plot_income_distribution(bins)
    # Unlike the one-point bins, each row here pools the entire upper tail.
    tails = {p: proportions(pooled[pooled.bin > p]) for p in (90, 95, 98, 99)}
    np.testing.assert_allclose(tails[99]["covered"], bins.at_or_above_pct.iloc[-1])
    return len(pooled), tails


def sensitivity(rows):
    """Apply the mixture in Section 5.1 by exact survey reweighting.

    Integrate over the weighted empirical top-income distribution instead
    of taking a finite random subsample. Each year preserves Tehran's mass,
    the corrected high-X observations and all non-Tehran weights.
    """
    from B_1_estimation import Distribution
    from B_2_analysis import national
    records = []
    for year, row in rows.items():
        t = row.wave.tehran
        base = row.corrected
        n_high = len(row.tail.rents)
        low_weight = base.weight[n_high:].sum()
        for p in (95, 99):
            threshold = weighted_cutoffs(t, "Daramad", [p])[0]
            donors = t[t.Daramad > threshold]
            for m in (0, .001, .005, .01):
                weights = base.weight.copy()
                weights[n_high:] *= 1-m
                tehran = Distribution(base.income, weights)
                if m:
                    extra = m*low_weight * donors.weight.to_numpy()/donors.weight.sum()
                    tehran = tehran.together(Distribution(donors.income.to_numpy(), extra))
                np.testing.assert_allclose(tehran.weight.sum(), base.weight.sum())
                np.testing.assert_array_equal(tehran.weight[:n_high], base.weight[:n_high])
                scenario = national(tehran, row.wave.other).summary()
                if not m:
                    for key in ("gini", "top1"):
                        np.testing.assert_allclose(scenario[key], row.iran[key])
                records.append(dict(year=year, p=p, m=m, gini=scenario["gini"],
                                    top1=scenario["top1"]))
    return pd.DataFrame(records).groupby(["p", "m"])[["gini", "top1"]].mean()

