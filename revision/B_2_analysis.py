"""Run the paper's annual estimates. No notebook execution or sample exports."""
from dataclasses import dataclass
import numpy as np
from A_1_inputs import SEED, YEARS
from B_1_estimation import Distribution, Wave, Tail, mix


THRESHOLDS = (80, 85, 95, 90)  # original legend order
SCREEN = 3
PARETO_CUTOFF = 95


def draw_stream(n_survey, after_pareto=True):
    """Replay the state of NumPy's legacy RandomState in the Pareto notebook.

    Cell 46 consumes one uniform per HEIS record to break ties. Cell 90
    consumes one uniform per simulated Pareto income, one million per year.
    Advancing the stream directly makes the benchmark independent of whether
    the comparator is run, and of its chosen income cutoff or parameter values.
    """
    rng = np.random.RandomState(SEED)
    rng.random_sample(n_survey)
    if after_pareto:
        for _ in YEARS:
            rng.random_sample(1_000_000)
    return rng


def national(tehran, other):
    # Cell 93 ranks the Tehran sample before appending the other provinces.
    # This order matters for tied incomes at a national percentile boundary.
    return Distribution(*tehran.ordered()).together(other)


@dataclass
class Estimates:
    wave: Wave
    tail: Tail
    corrected: Distribution
    survey: dict
    iran: dict
    params: dict
    tehran_gini: tuple
    alternatives: dict
    cleaned: dict
    parametric: dict

    def income_distributions(self):
        """Full HEIS and benchmark distributions, with unchanged national weights."""
        return {"Tehran": (self.wave.survey, self.corrected),
                "Iran": (self.wave.iran, national(self.corrected, self.wave.other))}


def bottom_forty(rows):
    """Within-year national comparisons for Figure A.9 and the two documents."""
    def series(field, key):
        return np.array([getattr(rows[y], field)[key] for y in YEARS])

    def change(key):
        return 100 * (series("iran", key) / series("survey", key) - 1)

    return dict(survey=series("survey", "deciles")[:, :4].sum(axis=1),
                corrected=series("iran", "deciles")[:, :4].sum(axis=1),
                deciles=change("decile_means"), bottom=change("bottom40_mean"),
                national=change("mean"))


def estimate(waves, n_survey):
    benchmark = draw_stream(n_survey)
    alternatives = draw_stream(n_survey)
    parametric = draw_stream(n_survey, after_pareto=False)
    # Keep the threshold-first simulation order of the notebook. The P90
    # series below comes from the same corrected distribution as Table 2.
    by_cutoff = {year: {} for year in waves}
    for p in THRESHOLDS:
        if p == 90:
            continue
        for year, wave in waves.items():
            simulation = wave.tail(p).predict(alternatives)
            by_cutoff[year][p] = national(simulation, wave.other).summary()
    rows = {}
    for year, wave in waves.items():
        tail = wave.tail()
        corrected = tail.predict(benchmark)
        iran = national(corrected, wave.other).summary()
        variants = by_cutoff[year]
        variants[90] = iran
        # Match the disturbances on surviving transactions. Only the set of
        # sales and the density-based mixture weight change in the screen.
        screened = wave.tail(screen=SCREEN)
        keep = ~(wave.z[wave.prices > wave.convert(tail.cutoff)] > SCREEN)
        np.testing.assert_array_equal(tail.prices[keep], screened.prices)
        surviving = corrected.income[:len(tail.prices)][keep]
        cleaned = mix(screened.low, surviving, screened.lam, wave.tehran.weight.sum())
        rows[year] = Estimates(
            wave, tail, corrected, wave.iran.summary(), iran, tail.parameters(corrected),
            (wave.survey.summary()["gini"], corrected.summary()["gini"]),
            variants, national(cleaned, wave.other).summary(),
            wave.pareto_comparison(parametric, PARETO_CUTOFF))
    return rows
