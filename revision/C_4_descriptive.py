"""Decile heatmaps, province shares and the PSU nonresponse figure."""
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Rectangle
from A_1_inputs import HERE, IWD
from C_2_distributions import plt, save

INPUTS = HERE / "inputs"


def heatmaps(survey):
    """Pareto cell 81. pd.qcut bins the rank variables across the pooled sample."""
    heis = survey[survey.province == 23]
    iwd = pd.read_stata(IWD, columns=["Fy", "FRent"])
    plots = [
        (heis.fy, heis.fx, "House Expenditure Decile", "Income Decile",
         "income_houseprice_decile_year96_Tehran"),
        (iwd.Fy, iwd.FRent, "Reported Income", "Total Electronic Payment (proxy for income)",
         "income_tax_joint_dist_1402"),
    ]
    for y, x, xlabel, ylabel, name in plots:
        ybin = pd.qcut(y, 10, labels=False) + 1
        xbin = pd.qcut(x, 10, labels=False) + 1
        cells = 100 * pd.crosstab(ybin, xbin, normalize=True)
        assert cells.shape == (10, 10) and np.isclose(cells.sum().sum(), 100)
        fig, ax = plt.subplots(figsize=(7, 7))
        sns.heatmap(cells, annot=True, fmt=".1f", cmap="YlGnBu", cbar=False,
                    vmin=0, vmax=6.5, ax=ax)
        ax.set_xlabel(xlabel, fontsize=14, labelpad=10)
        ax.set_ylabel(ylabel, fontsize=14, labelpad=10)
        ax.tick_params(labelsize=13)
        ax.invert_yaxis()
        save(fig, name)


def province_shares(counts):
    """MRUD sales shares and the 2016 population counts in both notebooks' cell 17."""
    d = pd.read_csv(INPUTS / "population.csv")
    assert d.population.sum() == 79_926_270
    pct = np.round(counts.reindex(d.registry_code[:-1]).to_numpy()*100)
    series = [np.r_[pct, 100-pct.sum()], d.population]
    # Use the submitted panel positions in PDF points. tight_layout has
    # changed its padding and label placement across Matplotlib versions.
    width, height = 1431.399, 712.034
    fig = plt.figure(figsize=(width/72, height/72))
    for i, (values, title) in enumerate(zip(series, ["house transaction", "population"])):
        x, y, radius = [(332.709, 344.806, 249.180), (1103.897, 344.367, 249.909)][i]
        half = 1.25 * radius
        ax = fig.add_axes([(x-half)/width, (y-half)/height, 2*half/width, 2*half/height])
        _, labels, numbers = ax.pie(
            values, startangle=90, labels=d.province, colors=["lightgray"] + ["white"]*9,
            autopct="%1.0f%%", wedgeprops=dict(edgecolor="black", linewidth=2))
        plt.setp(labels, fontsize=16)
        plt.setp(numbers, fontsize=10)
        fig.text(x/width, 686.6/height, f"Panel ({'ab'[i]}): {title}", fontsize=24, ha="center")
    save(fig, "province_share_population_transaction_new", tight=False)
    return 100 * d.loc[d.registry_code == 8, "population"].item() / d.population.sum()


def nonresponse():
    """The supplied PSU figure has quartiles and whiskers, no PSU microdata."""
    data = pd.read_csv(INPUTS / "psu_boxplots.csv")
    fig = plt.figure(figsize=(588/72, 315/72))
    ax = fig.add_axes([56.32/588, 31.26/315, 526.95/588, 279.01/315])
    ax.set_axisbelow(True)
    ax.set(xlim=(18.85, 19.95), ylim=(.4, 4.6), xticks=np.arange(19, 20, .25),
           yticks=[1, 2, 3, 4], yticklabels=data.nonresponse)
    ax.set_xticks(np.arange(18.875, 20, .25), minor=True)
    ax.grid(axis="x", which="minor", color="#ebebeb", lw=.53)
    ax.grid(color="#ebebeb", lw=1.07)
    for i, row in enumerate(data.itertuples(), 1):
        ax.hlines(i, row.lower, row.upper, color="#333333", lw=1.07)
        ax.add_patch(Rectangle((row.q1, i-.375), row.q3-row.q1, .75, facecolor="white",
                               edgecolor="#333333", lw=1.07, zorder=3))
        ax.vlines(row.median, i-.375, i+.375, color="#333333", lw=2.13, zorder=4)
    ax.set_xlabel("average income (log)", fontsize=11, fontname="Arial", labelpad=2)
    ax.set_ylabel("non-response (percentage range)", fontsize=11, fontname="Arial", labelpad=2)
    ax.tick_params(colors="#4d4d4d", labelsize=9, length=2.7, pad=2)
    ax.tick_params(which="minor", length=0)
    plt.setp(ax.get_xticklabels()+ax.get_yticklabels(), fontname="Arial")
    save(fig, "Nonresponse2", tight=False, transparent=False)
