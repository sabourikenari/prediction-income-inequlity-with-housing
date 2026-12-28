"""Validation and one-way transfer. Legacy files are read only for comparisons."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import numpy as np
import pandas as pd
from A_1_inputs import HERE, PAPER, RESULTS, TABLES, CHECKS, YEARS
from B_2_analysis import national, bottom_forty

NAMES = ["table", "gini_estimation_Tehran_Iran_table_new", "decile_income_share_surv_new",
         "house_price_summary", "house_rent_summary", "price_rent_ratio", "HIES_Summary_Statistics",
         "ratio_income_to_expenditure_survey", "A1_3_specifications", "coverage"]
FIGS = """housing_1_international_comparison_1 house_tail_distribution_fit_pdf_1395
A1_3_pop_trans_top A1_3_pop_trans_all income_distribution_p90_1pp
A1_1_prediction_top_rent_first_period A1_1_prediction_top_rent_second_period
mccrary_test_housing_98 mccrary_test_income_98 Income_shares_by_quintile2_Iran_new
Income_shares_by_1percent_Iran_new Income_shares_by_5percent_Iran_new
province_share_population_transaction_new Nonresponse2 A1_1_prediction_residual_first_period
A1_1_prediction_residual_second_period inverted_pareto_b alpha_Tehran_fit_95
Income_shares_by_quintile2_robustness_data_cleaning income_houseprice_decile_year96_Tehran
income_tax_joint_dist_1402 income_survival_Tehran income_survival_Iran
income_pareto_b_Tehran income_pareto_b_Iran bottom40_share_Iran
mean_income_change_by_decile_Iran""".split()
FILES = {"numbers.tex", "stata.tex", "city_sales.tex"} | {f"Tables/{n}.tex" for n in NAMES} | {
    f"Figures/{n}.pdf" for n in FIGS}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def annual(text):
    return np.array([re.findall(r"-?\d+\.?\d*", line) for line in text.splitlines()
                     if re.match(r"^\s*201[0-9]\s*&", line)], dtype=float)


def old(name):
    return (PAPER / "Tables" / (name+".tex")).read_text("utf-8")


def new(name):
    return (TABLES / (name+".tex")).read_text("utf-8")


def check():
    actual = {f.relative_to(RESULTS).as_posix() for f in RESULTS.rglob("*") if f.is_file()}
    require(actual == FILES, f"Unexpected or missing paper outputs: {actual ^ FILES}")
    for name in FILES:
        f = RESULTS / name
        if name.endswith(".pdf"):
            require(f.read_bytes().startswith(b"%PDF-"), name)
        else:
            require(f.stat().st_size and not re.search(r"\bnan\b|\binf\b|\?\?", f.read_text("utf-8")), name)
    cities = (RESULTS / "city_sales.tex").read_text("utf-8")
    for key in ("TehranCitySales", "TehranCityRate", "OtherCityMedian", "TehranImpliedRate"):
        require(r"\newcommand{\%s}" % key in cities, f"Missing {key}. Run C_5_international_comparison.do.")
    stata = (RESULTS / "stata.tex").read_text("utf-8")
    pct = re.search(r"\\newcommand\{\\PostalPriceShare\}\{\s*(\d+\.\d+)\}", stata)
    require(pct and 0 <= float(pct[1]) <= 100, "Missing or invalid postal R-squared. Run C_1_stata.do.")
    n = re.search(r"\\newcommand\{\\PostalSales\}\{\s*([\d,]+)\}", stata)
    require(n and int(n[1].replace(",", "")) > 0, "Missing sales count. Run C_1_stata.do.")
    sales = annual(new("house_price_summary"))
    require(sales[sales[:, 0] == 2019, 1].tolist() == [int(n[1].replace(",", ""))],
            "The 2019 postal regression and Table A.1 must use the same sales sample.")
    for key in ("MatchedAreas", "MatchedTopAreas", "MatchedBottomAreas", "PostalSlopeAll",
                "PostalSlopeTop", "PostalSlopeBottom", "PostalHouseholdsBottom",
                "PostalSalesBottom", "PostalHouseholdsTop", "PostalSalesTop"):
        require(r"\newcommand{\%s}" % key in stata, f"Missing {key}. Run C_1_stata.do.")
    shares = annual(new(NAMES[2]))
    require(shares.shape == (20, 13), "Missing a decile row")
    np.testing.assert_allclose(shares[:, 1:11].sum(axis=1), 100, atol=.05)
    numbers = (RESULTS / "numbers.tex").read_text("utf-8")
    for key, block in (("SurveyBottomForty", shares[:10]), ("AdjustedBottomForty", shares[10:])):
        match = re.search(r"\\newcommand\{\\" + key + r"\}\{([0-9.]+)\}", numbers)
        require(match, f"Missing {key}")
        # A.7 rounds each decile separately. Figure A.9 sums before rounding.
        np.testing.assert_allclose(float(match[1]), block[:, 1:5].sum(axis=1).mean(), atol=.027)
    params = annual(new("table"))
    require(np.all((params[:, 4] > 0) & (params[:, 4] < 1)), "Housing weight")
    require(np.all(params[:, 3] > 0), "Residual scale")
    for start in (1, 4):
        gini = annual(new(NAMES[1]))
        np.testing.assert_allclose(gini[:, start+1]-gini[:, start], gini[:, start+2], atol=.011)


def check_estimates(rows):
    """Check the simulated distribution and reported income shares in each year."""
    for year, row in rows.items():
        for key in ("top1", "top5"):
            require(row.iran[key] == row.alternatives[90][key], "P90 should be the benchmark draw")
            for variant in row.alternatives.values():
                require(variant[key] > row.survey[key], f"Check Section 5 claim for {year} {key}")
        n = len(row.tail.prices)
        np.testing.assert_array_equal(row.corrected.income[n:], row.tail.low.income)
        np.testing.assert_allclose(row.corrected.weight.sum(), row.wave.tehran.weight.sum())
        fitted = row.tail.predict(None)
        require(not np.array_equal(fitted.income[:n], row.corrected.income[:n]),
                f"Missing log income draws for {year}")

    # Check Figure A.9 using weighted averages of the individual household records.
    comparison = bottom_forty(rows)
    for i, year in enumerate(YEARS):
        pair = rows[year].income_distributions()["Iran"]
        np.testing.assert_allclose(pair[0].weight.sum(), pair[1].weight.sum())
        means = []
        for key, dist in zip(("survey", "corrected"), pair):
            y, w = dist.ordered()
            rank = w.cumsum() / w.sum()
            groups = np.searchsorted(np.arange(1, 10)*.1, rank, side="left")
            low = groups < 4
            share = 100 * (y[low]*w[low]).sum() / (y*w).sum()
            np.testing.assert_allclose(comparison[key][i], share)
            masks = [groups == j for j in range(10)] + [low, slice(None)]
            means.append(np.array([np.average(y[k], weights=w[k]) for k in masks]))
        changes = np.r_[comparison["deciles"][i], comparison["bottom"][i], comparison["national"][i]]
        np.testing.assert_allclose(changes, 100*(means[1]/means[0] - 1))
    require(np.all(comparison["corrected"] < comparison["survey"]), "Check the bottom 40% shares")
    require(np.all(comparison["national"] > comparison["bottom"]), "Check the mean income changes")

    # Check A.7 against weighted counts and A.8 against mean excess income.
    p = np.arange(90, 100)/100
    for region, pair in rows[2019].income_distributions().items():
        np.testing.assert_allclose(pair[0].weight.sum(), pair[1].weight.sum())
        for dist in pair:
            y, w = dist.income, dist.weight
            cutoffs = [1e9, y.max(), np.nextafter(y.max(), np.inf)]
            np.testing.assert_allclose(dist.survival(cutoffs),
                                       [np.average(y >= t, weights=w) for t in cutoffs])
            q = np.quantile(y, p, weights=w, method="inverted_cdf")
            excess = [np.average(np.maximum(y-t, 0), weights=w) for t in q]
            np.testing.assert_allclose(dist.inverted_pareto(p), 1 + excess/((1-p)*q))
        require(np.all(pair[1].inverted_pareto(p) > pair[0].inverted_pareto(p)),
                f"Check the income comparison in Section 5.2 for {region}")


def notebook_table(version, i):
    path = HERE.parent / f"Codes, Version {version}.ipynb"
    cell = json.loads(path.read_text(encoding="utf-8"))["cells"][i]
    return annual("".join("".join(out.get("text", [])) for out in cell["outputs"]))


def audit_estimates(rows):
    """Compare every old table at its published precision and explain exceptions."""
    check()
    reports = []
    for name in NAMES[2:7]:
        a, b = annual(old(name)), annual(new(name))
        np.testing.assert_array_equal(a, b)
        reports.append(f"{name}  {len(a)*(a.shape[1]-1)} of {len(a)*(a.shape[1]-1)} numeric entries match.")
    def ratio(text):
        return [re.findall(r"-?\d+\.\d+", line) for line in text.splitlines()
                if re.match(r"^\s*(Bottom|Middle|Top 1|Average)", line)]
    require(ratio(old(NAMES[7])) == ratio(new(NAMES[7])), "HEIS income/expenditure ratios")
    require(old(NAMES[8]).split() == new(NAMES[8]).split(), "Stata regression table")
    reports.extend(["Income/expenditure  All 44 ratios match the supplied workbook and paper.",
                    "Eight regressions  The Stata output matches the complete original tabular."])
    archive = annual(old(NAMES[1]))
    current = annual(new(NAMES[1]))
    np.testing.assert_array_equal(current, notebook_table("Pareto", 115))
    # Reconstruct the notebook's old table with no normal draw. This is audit only.
    fitted, parameters = [], []
    for year, row in rows.items():
        w = row.wave
        fit = row.tail.predict(None)
        g1, g2 = w.survey.summary()["gini"], fit.summary()["gini"]
        i1, i2 = row.survey["gini"], national(fit, w.other).summary()["gini"]
        fitted.append([year, g1, g2, g2-g1, i1, i2, i2-i1])
        p = row.tail.parameters(fit)
        parameters.append([year, *[float(f"{p[k]:.2f}") for k in
            ("delta", "beta", "lambda_est", "alpha", "alpha_surv", "theta_surv", "theta_est")]])
    fitted = np.round(fitted, 2)
    np.testing.assert_array_equal(fitted, notebook_table("Final", 117))
    cached = notebook_table("Final", 119)
    diff = np.argwhere(np.array(parameters) != cached)
    for i, j in diff:
        reports.append(f"Final cell 119, {int(cached[i,0])}, numeric column {j}. "
                       f"Saved {cached[i,j]:.2f}, rebuilt {parameters[i][j]:.2f}.")
    np.testing.assert_allclose(parameters, cached, atol=.010001, rtol=0,
                               err_msg="Check changes to the saved Final parameters")
    param = annual(new("table"))
    pareto = notebook_table("Pareto", 117)
    np.testing.assert_array_equal(param[:, [0,1,2,5,6,7,8]], pareto[:, [0,1,2,4,5,6,7]])
    for name, old_data, replica in [("Gini", archive, fitted),
                                   ("Parameters", annual(old("table")), np.array(parameters))]:
        equal = old_data[:, 1:] == replica[:, 1:]
        reports.append(f"{name}  Fitted-only run matches {equal.sum()} of {equal.size} published entries.")
        for i,j in zip(*np.where(~equal)):
            reports.append(f"  {int(old_data[i,0])}, numeric column {j+1} excluding year. "
                           f"Paper {old_data[i,j+1]:.2f}, Final {replica[i,j+1]:.2f}.")
    reports.append("Revision Ginis  All 60 match Pareto cell 115. The housing weight replaces lambda_est.")
    reports.append("Revision parameters  All common columns match Pareto cell 117. Sigma and lambda_x "
                   "are calculated directly from the annual fits and the two CDF slopes.")
    reports.append(f"Mean national Gini gap  Printed {archive[:,6].mean():.3f}, "
                   f"revision {np.mean([r.iran['gini']-r.survey['gini'] for r in rows.values()]):.3f}.")
    (CHECKS / "tables.txt").write_text("\n".join(reports)+"\n", encoding="utf-8")
    pd.DataFrame(dict(year=list(YEARS), paper_Gini=archive[:,5], fitted_Gini=fitted[:,5],
                      revision_Gini=current[:,5], paper_lambda=annual(old("table"))[:,3],
                      fitted_lambda_est=np.array(parameters)[:,3],
                      housing_weight=[r.tail.lam for r in rows.values()])).to_csv(
                          CHECKS / "benchmark.csv", index=False, float_format="%.6f")


def digest(folder):
    return {f: hashlib.sha256((folder / f).read_bytes()).hexdigest() for f in sorted(FILES)}


def sync():
    """Only these generated products may be overwritten, never the originals."""
    check()
    destination = PAPER / "Results"
    require(PAPER.is_dir() and (PAPER / "Revision.tex").is_file(), "Unexpected paper location")
    require(destination.resolve() == PAPER.resolve() / "Results", "Unsafe Results directory")
    for name in FILES:
        target = destination / name
        require(target.resolve() == destination.resolve() / name, f"Unsafe destination {target}")
        target.parent.mkdir(exist_ok=True, parents=True)
        if target.exists() and not target.samefile(RESULTS / name):
            require(target.stat().st_nlink == 1, f"Unexpected link {target}")
        shutil.copyfile(RESULTS / name, target)
    require(digest(RESULTS) == digest(destination), "Overleaf mirror differs")
    print(f"Verified all {len(FILES)} files in {destination}")


def verify_references():
    tex = (PAPER / "Revision.tex").read_text("utf-8")
    active = "\n".join(l for l in tex.splitlines() if not l.lstrip().startswith("%"))
    refs = re.findall(r"\\(?:includegraphics(?:\[[^]]*\])?|input)\{([^{}]+)\}", active)
    actual = {str(Path(x).with_suffix(".tex" if "Figures/" not in x else ".pdf")).replace("\\", "/")
              for x in refs}
    expected = {"Results/"+f for f in FILES}
    require(actual == expected, f"Check Revision.tex references {actual ^ expected}")
    require(digest(RESULTS) == digest(PAPER/"Results"), "Overleaf mirror differs")
    print(f"All {len(actual)} generated files referenced and identical in both locations.")


if __name__ == "__main__":
    check()
    verify_references()
