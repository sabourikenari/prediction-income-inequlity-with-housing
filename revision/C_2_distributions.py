"""Housing diagnostics, reconstruction densities and the 2019 income tails."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde
from A_1_inputs import FIGURES


def save(fig, name, tight=True, transparent=True):
    fig.savefig(FIGURES / (name + ".pdf"), bbox_inches="tight" if tight else None,
                transparent=transparent, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def axes(size, xlabel, ylabel, ticks=13):
    fig, ax = plt.subplots(figsize=size)
    ax.set_xlabel(xlabel, fontsize=16, labelpad=10)
    ax.set_ylabel(ylabel, fontsize=16, labelpad=10)
    ax.spines[["right", "top"]].set_visible(False)
    if ticks:
        ax.tick_params(labelsize=ticks)
    return fig, ax


def housing_tail(wave):
    # Drop only the last order statistic, where -log(1-G) would be infinite.
    t = wave.tehran
    threshold = wave.convert(t.loc[t.fx >= .9, "rent"].min())
    prices = wave.prices[wave.prices > threshold][:-1]
    fig, ax = axes((10, 6), "house price (in million Toman)", "probability density")
    ax.hist(wave.convert(t.loc[t.fx >= .9, "rent"]), bins=7, density=True,
            label="Distribution in Household Survey", alpha=.5, color="gray")
    ax.hist(prices, bins=2000, density=True, label="Distribution in Real Estate Data", alpha=.5)
    ax.set(xlim=(200, 3000), xticks=np.arange(300, 3000, 300))
    ax.legend(loc="best", edgecolor="gray", prop={"size": 14}, handlelength=2.2)
    ax.grid(alpha=.5)
    save(fig, "house_tail_distribution_fit_pdf_1395")

    x = -np.log(1 - np.arange(1, len(prices)+1) / (len(prices)+1))
    y = np.log(prices)
    slope, intercept = np.polyfit(x, y, 1)
    groups = pd.DataFrame(dict(x=x, y=y)).groupby(pd.qcut(x, 40), observed=True).mean()
    fig, ax = axes((9, 6), r"$-\log(1-G_2(y))$", "log house price", ticks=None)
    ax.scatter(groups.x, groups.y)
    line = np.linspace(groups.x.min(), groups.x.max(), 3)
    ax.plot(line, line*slope + intercept, linewidth=1, color="black")
    ax.grid(axis="y", alpha=.5)
    save(fig, "alpha_Tehran_fit_95")

    # Preserve the notebook's treatment and ordering of equal prices.
    df = pd.DataFrame({"value": prices}).sort_values("value")
    df["rank"] = np.arange(1, len(df)+1) / len(df) * 100
    df.sort_values("value", ascending=False, inplace=True)
    df["b"] = df.value.cumsum() / np.arange(1, len(df)+1) / df.value
    df = df[df["rank"] < 99]
    fig, ax = axes((9, 6), "percentile rank", "inverted Pareto coefficient b(p)")
    ax.plot(df["rank"], df.b)
    ax.grid(alpha=.5)
    save(fig, "inverted_pareto_b")


def housing_density(row):
    t = row.tail
    value = np.r_[t.rents, t.low.rent]
    weights = row.corrected.weight
    high = np.arange(len(value)) < len(t.rents)
    cutoff = t.rents.min()
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for mask, bins, color, alpha, scaled in [
        (high, 2500, "orange", .2, False), (~high, 15, "gray", .14, False),
        (high, 2500, "orange", .56, True), (~high, 15, "gray", .43, True)
    ]:
        _, _, bars = ax.hist(value[mask], weights=weights[mask], bins=bins, color=color,
                             edgecolor="black", alpha=alpha, density=True)
        if scaled:
            factor = weights[mask].sum() / weights.sum()
            for bar in bars:
                bar.set_height(bar.get_height() * factor)
    grid = np.linspace(0, cutoff*2, 2000)
    density = gaussian_kde(value, weights=weights)(grid)
    ax.plot(grid, density, color="black", linewidth=2.4)
    for x, y, label, size, color, alpha in [
        (1.3, .99, r"$f_X^2=f_X^2(x \mid X > \tau_x)$", 17, "red", .5),
        (1.3, .33, r"$\lambda_x f_X^2$", 17, "red", 1),
        (.25, 2.5, r"$f_X^1=f_X^1(x \mid X < \tau_x)$", 16, "blue", .5),
        (.25, 1.9, r"$(1-\lambda_x) f_X^1$", 16, "blue", 1),
        (.1, .35, r"$(1-\lambda_x) f_X^1 + \lambda_x f_X^2$", 18, "black", 1),
    ]:
        ax.text(cutoff*x, max(density)*y, label, fontsize=size, color=color, alpha=alpha)
    ax.axvline(cutoff, color="orange", alpha=.7, linestyle="--", linewidth=1.5)
    ax.set_xlabel("Housing Value", fontsize=14)
    ax.set_ylabel("Density", fontsize=14)
    ax.grid(linewidth=.4, alpha=.5)
    ax.set_xlim(-5e6, cutoff*2)
    save(fig, "mccrary_test_housing_98")


def income_density(row):
    income, weights = row.corrected.income, row.corrected.weight
    high = np.arange(len(income)) < len(row.tail.rents)
    counts, edges = np.histogram(income, bins=1000, weights=weights)
    added, _ = np.histogram(income[high], bins=edges, weights=weights[high])
    widths = np.diff(edges)
    centers = edges[:-1] + widths/2
    total = counts / (weights.sum()*widths)
    simulated = added / (weights.sum()*widths)
    fig, ax = plt.subplots(figsize=(10.4, 5.2))
    ax.bar(centers, total, width=widths, color="lightgray", edgecolor="black",
           linewidth=.2, label="From household survey")
    ax.bar(centers, simulated, width=widths, bottom=total-simulated, color="orange",
           edgecolor="black", linewidth=.2, hatch="///", label="From supplementary data")
    grid = np.linspace(0, 2.8e9, 2000)
    ax.plot(grid, gaussian_kde(income, weights=weights)(grid), color="black", linewidth=2.4)
    ax.set_xlabel("Income", fontsize=14)
    ax.set_ylabel("Density", fontsize=14)
    ax.grid(linewidth=.4, alpha=.5)
    ax.set_xlim(-1e7, 2.8e9)
    ax.legend()
    save(fig, "mccrary_test_income_98")


def income_tails(row):
    """Figures A.7 and A.8 use the same 2019 benchmark draw as Figure 5."""
    styles = [dict(label="HEIS", color="#202020", ls="-"),
              dict(label="Corrected", color="#ad3528", ls=(0, (4, 1.6)))]
    percentiles = np.arange(90, 100)

    def panel():
        fig, ax = plt.subplots(figsize=(4.1, 3.05), layout="constrained")
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["bottom", "left"]].set_color("#67737b")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce1e4", lw=.65)
        ax.tick_params(length=3, color="#67737b")
        return fig, ax

    def finish(fig, ax, name):
        ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(.5, 1.01),
                  borderaxespad=0, frameon=False, handlelength=2.5, columnspacing=1.5)
        save(fig, name, tight=False, transparent=False)

    with plt.rc_context({"font.family": "DejaVu Serif", "mathtext.fontset": "dejavuserif",
                         "font.size": 10, "pdf.fonttype": 42, "axes.labelpad": 6}):
        for region, pair in row.income_distributions().items():
            fig, ax = panel()
            unit = 1e7  # one million 2016 tomans
            ax.set(xscale="log", yscale="log", xlim=(50, 4000), ylim=(.0001, 100),
                   xlabel=r"Annual income $y$ (million 2016 tomans)",
                   ylabel=r"Households with income $\geq y$ (%)")
            ax.set_xticks([50, 100, 200, 500, 1000, 2000, 4000],
                          ["50", "100", "200", "500", "1,000", "2,000", "4,000"])
            ticks = [.0001, .001, .01, .1, 1, 10, 100]
            ax.set_yticks(ticks, [str(v) for v in ticks])
            ax.xaxis.set_minor_locator(NullLocator())
            ax.yaxis.set_minor_locator(NullLocator())
            ax.axvline(pair[0].income.max()/unit, color="#838383", ls="--", lw=.9)
            for dist, style in zip(pair, styles):
                # S(y) includes ties at y and drops just to their right. Stop at
                # each sample maximum, since zero has no log coordinate.
                y = np.unique(np.r_[50*unit, dist.income[dist.income >= 50*unit]])
                s = 100*dist.survival(y)
                ax.step(y/unit, s, where="pre", lw=1.5, **style)
                ax.plot(y[-1]/unit, s[-1], "o", ms=4, color=style["color"])
            finish(fig, ax, "income_survival_" + region)

            fig, ax = panel()
            ax.set(xlabel="Household income percentile", ylabel=r"Inverted Pareto coefficient $b(p)$",
                   xlim=(89.75, 99.25), xticks=percentiles, ylim=(1.3, 2.0),
                   yticks=np.arange(13, 21)/10)
            for dist, style, marker in zip(pair, styles, ("o", "s")):
                ax.plot(percentiles, dist.inverted_pareto(percentiles/100), lw=1.6,
                        marker=marker, ms=4.5, **style)
            finish(fig, ax, "income_pareto_b_" + region)
