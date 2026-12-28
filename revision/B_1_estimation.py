"""Household distributions, Final cell 89 and Pareto cells 90 and 93.

The empirical correction takes only a *housing* cutoff. Income thresholds
enter post-estimation summaries and the separate parametric comparison.
"""
from dataclasses import dataclass
import numpy as np
import pandas as pd
import statsmodels.api as sm

from A_1_inputs import YEARS


def pareto_shape(values, weights=None):
    """Weighted Pareto maximum likelihood with the observed minimum as scale."""
    return 1 / np.average(np.log(values) - np.log(np.min(values)), weights=weights)


def slope(x, y):
    """Local CDF slope with an intercept, as in the two mt.reg calls."""
    x = np.asarray(x) - np.mean(x)
    return np.dot(x, y) / np.dot(x, x)


@dataclass
class Distribution:
    income: np.ndarray
    weight: np.ndarray

    @classmethod
    def from_survey(cls, d):
        return cls(d.income.to_numpy(), d.weight.to_numpy())

    def together(self, other):
        return Distribution(np.r_[self.income, other.income], np.r_[self.weight, other.weight])

    def ordered(self):
        order = np.argsort(self.income)
        return self.income[order], self.weight[order]

    def survival(self, thresholds):
        """Share of all households at or above each income, including ties."""
        y, w = self.ordered()
        tail = np.r_[w[::-1].cumsum()[::-1], 0.]
        return tail[np.searchsorted(y, thresholds, side="left")] / tail[0]

    def inverted_pareto(self, p):
        """Mean income in the top 1-p divided by the weighted p-quantile."""
        y, w = self.ordered()
        cumulative = w.cumsum()
        boundary = np.asarray(p) * cumulative[-1]
        k = np.searchsorted(cumulative, boundary)
        # Integrate the empirical quantile function, splitting the boundary weight.
        upper = np.r_[(y*w)[::-1].cumsum()[::-1], 0.]
        total = upper[k+1] + (cumulative[k] - boundary) * y[k]
        return total / ((cumulative[-1] - boundary) * y[k])

    def summary(self):
        """Notebook's end-of-record rule for percentile boundaries, in percent."""
        y, w = self.ordered()
        rank = w.cumsum() / w.sum()
        mass = y * w
        share = 100 * mass / mass.sum()
        gini = np.dot(share, 2 * rank - w / w.sum() - 1)
        def bands(values, step, n):
            cut = np.searchsorted(rank, np.arange(1, n) * step, side="right")
            return np.array([a.sum() for a in np.split(values, cut)])
        # Use the same whole records for the means in Figure A.9 and shares
        # in Table A.7. The actual weight in a decile can differ slightly from 10%.
        totals = bands(mass, .1, 10)
        weights = bands(w, .1, 10)
        return dict(gini=gini, deciles=bands(share, .1, 10), quintiles=bands(share, .2, 5),
                    decile_means=totals/weights, mean=mass.sum()/w.sum(),
                    bottom40_mean=totals[:4].sum()/weights[:4].sum(),
                    top5=share[rank > .95].sum(), top1=share[rank > .99].sum())


@dataclass
class Wave:
    year: int
    tehran: pd.DataFrame
    other: Distribution
    iran: Distribution
    prices: np.ndarray
    z: np.ndarray
    ratio: float
    delta: float
    beta: float
    sigma: float

    @property
    def survey(self):
        return Distribution.from_survey(self.tehran)

    def convert(self, rent):
        return rent * self.ratio * (100 / 3) / 1e7

    def tail(self, percentile=90, screen=None):
        """Final, lines estimating g1Tau and g2Tau, then matching population mass."""
        t = self.tehran
        cutoff = t.loc[t.fx >= percentile / 100, "rent"].min()
        low = t[t.rent < cutoff].sort_values("rent")
        rank = low.weight.cumsum() / low.weight.sum()
        left = slope(low.rent[rank > .9], rank[rank > .9])
        sel = self.prices > self.convert(cutoff)
        if screen is not None:
            sel &= ~(self.z > screen)
        prices = self.prices[sel]
        rents = prices * 1e7 / (self.ratio * (100 / 3))
        rank = np.arange(1, len(rents)+1) / len(rents)
        right = slope(rents[rank < .1], rank[rank < .1])
        lam = left / (left + right)
        if not (left > 0 and right > 0 and 0 < lam < 1):
            raise ValueError(f"Check estimated density at {self.year} P{percentile}")
        return Tail(self, cutoff, lam, prices, rents)

    def pareto_comparison(self, rng, percentile):
        """Estimate the national distribution with a Pareto income tail."""
        t = self.tehran
        tau = t.loc[t.fy >= percentile / 100, "income"].min()
        typical_rent = t.loc[(t.income > .9*tau) & (t.income < 1.1*tau), "rent"].mean()
        prices = self.prices[self.prices > self.convert(typical_rent)]
        x = -np.log(1 - np.arange(1, len(prices)) / len(prices))
        y = np.log(prices[:-1]) - np.log(prices.min())
        theta = np.dot(x, x) / np.dot(x, y) / self.beta
        low = t[t.income < tau].sort_values("income")
        cum = low.weight.cumsum()
        left = slope(low.income[cum > .9], cum[cum > .9])
        right = theta / tau * 1e7
        lam = left / (left + right)
        y = (rng.pareto(theta, 1_000_000) + 1) * tau
        return mix(low, y, lam, t.weight.sum()).together(self.other).summary()


def mix(low, high_income, lam, total):
    """Preserve survey incomes below the split, including high-income respondents."""
    upper_weight = low.weight.sum() / ((1/lam - 1) * len(high_income))
    income = np.r_[high_income, low.income.to_numpy()]
    weights = np.r_[np.full(len(high_income), upper_weight), low.weight.to_numpy()]
    weights *= total / weights.sum()
    np.testing.assert_allclose(weights[:len(high_income)].sum() / total, lam)
    return Distribution(income, weights)


@dataclass
class Tail:
    wave: Wave
    cutoff: float
    lam: float
    prices: np.ndarray
    rents: np.ndarray

    @property
    def low(self):
        return self.wave.tehran[self.wave.tehran.rent < self.cutoff]

    def predict(self, rng):
        """Pass None only to audit the fitted-only model of the Final notebook."""
        w = self.wave
        log_income = w.delta + w.beta * np.log(self.rents)
        if rng is not None:
            log_income += rng.normal(loc=0, scale=w.sigma, size=len(self.rents))
        return mix(self.low, np.exp(log_income), self.lam, w.tehran.weight.sum())

    def parameters(self, corrected):
        """The old lambda_est is a diagnostic based on a survey income rank."""
        w = self.wave
        t = w.tehran
        tau = t.loc[t.fy >= .9, "income"].min()
        y, weights = corrected.ordered()
        fy = weights.cumsum() / weights.sum()
        upper_x, upper_y = t[t.fx >= .90], t[t.income >= tau]
        return dict(delta=w.delta, beta=w.beta, sigma=w.sigma, lambda_x=self.lam,
                    lambda_est=1 - fy[y >= tau].min(),
                    alpha=pareto_shape(self.prices),
                    alpha_surv=pareto_shape(upper_x.rent, upper_x.weight),
                    theta_surv=pareto_shape(upper_y.income, upper_y.weight),
                    theta_est=pareto_shape(y[y >= tau], weights[y >= tau]))


def waves(survey, sales, ratios):
    """The annual regression uses individual HEIS records, not plotted bins."""
    good = survey.dropna(subset=["weight", "rent", "income"])
    good = good[(good.income != 0) & (good.rent >= 0)]
    by_year = {}
    for year in YEARS:
        d = good[good.year == year]
        t = d[d.province == 23].sort_values("income").copy()
        t["fy"] = t.weight.cumsum() / t.weight.sum()
        fit = t[(t.fx >= .7) & (t.income > 0) & (t.rent > 0)]
        model = sm.WLS(np.log(fit.income), sm.add_constant(np.log(fit.rent)),
                       weights=fit.weight / fit.weight.mean()).fit()
        q = sales[sales.year == year]
        by_year[year] = Wave(year, t, Distribution.from_survey(d[d.province != 23]),
                             Distribution.from_survey(d), q.totalPrice.to_numpy(), q.z.to_numpy(),
                             ratios.loc[year, "ratio"], *model.params, np.sqrt(model.scale))
    return by_year
