"""All paper tables except the regression table, which is written by Stata."""
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import numpy as np
from A_1_inputs import DATA, TABLES, YEARS


def latex_row(values):
    return " & ".join(map(str, values)) + r" \\"


def table(name, title, label, spec, header, lines, note, place="h", resize=False):
    body = [r"\begin{table}[" + place + "]", r"\centering\footnotesize",
            r"\caption{" + title + "}", r"\label{" + label + "}", r"\TableWithNote{%"]
    if resize:
        body.append(r"\resizebox{\linewidth}{!}{%")
    body.extend([r"\begin{tabular}{" + spec + "}", r"\toprule\toprule",
                 header, r"\midrule", *lines, r"\bottomrule", r"\end{tabular}"])
    if resize:
        body.append("}")
    body.extend(["}{" + note + "}", r"\end{table}"])
    (TABLES / f"{name}.tex").write_text("\n".join(body) + "\n", encoding="utf-8")


def annual_data(survey, sales, leases, ratios):
    heis, transaction, rental, matched = [], [], [], []
    for y in YEARS:
        d = survey[survey.year == y]
        t = d[d.province == 23]
        def avg(col):
            observed = t[col].notna()
            return np.average(t.loc[observed, col], weights=t.weight[observed])
        heis.append(latex_row([y, d.weight.count(), t.weight.count(), f"{avg('tedad'):.1f}",
                               f"{avg('income')/1e7:.1f}", f"{avg('spending')/1e7:.1f}"]))
        s = sales[sales.year == y]
        transaction.append(latex_row([y, s.id.count(), *[f"{s[k].mean():.1f}" for k in
                                                     ("totalPrice", "area", "age", "price")]]))
        a = leases[leases.year == y]
        rental.append(latex_row([y, a.district.count(), *[f"{a[k].mean():.1f}" for k in
                                                         ("deposit", "area", "age")]]))
        ratio = ratios.loc[y]
        matched.append(latex_row([y, *[f"{v:.1f}" for v in ratio.iloc[:4]],
                                  *[int(v) for v in ratio.iloc[4:]]]))
    table("HIES_Summary_Statistics", "Summary Statistics of Household Expenditure and Income Surveys",
          "HIES_Summary_Statistics", "crrrrr",
          latex_row(["Year", "N (Iran)", "N (Tehran)", "Household size", "Real income", "Real expenditure"]),
          heis, "This table reports the number of HEIS households in Iran and Tehran Province. "
          "The last three columns give weighted averages for Tehran Province. Income and "
          "expenditure are in millions of 2016 tomans (10 rials per toman).")
    table("house_price_summary", "Summary Statistics of Real Estate Transactions in Tehran",
          "house_price_summary", "crrrrr",
          latex_row(["Year", "Number", "Avg. total price", r"Avg. area (m$^2$)", "Avg. age",
                     r"Price per m$^2$"]), transaction,
          "This table summarizes residential sales in Tehran Province. Prices are in millions "
          "of nominal tomans and building age is in years.", place="H")
    table("house_rent_summary", "Summary Statistics of Rental Contracts in Tehran", "house_rent_summary",
          "crrrr", latex_row(["Year", "Number", "Avg. deposit equivalent", r"Avg. area (m$^2$)", "Avg. age"]),
          rental, "This table summarizes residential leases in Tehran Province. The deposit "
          "equivalent combines the security deposit and capitalized rent, in millions of "
          "nominal tomans. Building age is in years.", place="H")
    table("price_rent_ratio", "Matching Sales and Rental Contracts in Tehran", "price_rent_ratio",
          "crrrrrrr", latex_row(["Year", "Price/deposit", "P10", "Median", "P90", "Groups",
                                "Median price", "Median deposit"]), matched,
          "This table reports ratios of mean sale prices to mean deposit equivalents for matched "
          "groups of homes in Tehran. The annual ratio weights each group by its number of sales. "
          "Percentiles are unweighted. The last two columns report medians of group means "
          "in millions of nominal tomans.", place="H")


def income_expenditure():
    """Read the numeric Table worksheet of the supplied workbook without Excel."""
    with ZipFile(DATA / "HIES" / "pci_pce_ratio.xlsx") as book:
        sheets = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
        assert sheets[3].attrib["name"] == "Table"
        xml = ET.fromstring(book.read("xl/worksheets/sheet4.xml"))
    numbers = {c.attrib["r"]: float(c.find("{*}v").text) for c in xml.findall(".//{*}c")
               if c.get("t", "n") == "n" and c.find("{*}v") is not None}
    grid = [[numbers[f"{col}{row}"] for col in "BCDEFGHIJKL"] for row in range(1, 6)]
    assert grid[0] == list(range(2010, 2021))
    groups = [r"Bottom 1\%", r"Middle 1\%", r"Top 1\%", "Average"]
    body = [latex_row([group, *[f"{x:.2f}" for x in values]]) for group, values in zip(groups, grid[1:])]
    table("ratio_income_to_expenditure_survey", "Ratio of Income to Expenditures in Household Surveys",
          "tb:pci_pce", "l|*{11}{r}", latex_row(["", *map(int, grid[0])]), body,
          "This table reports income-to-expenditure ratios by group in the 2010--2020 HEIS.",
          resize=True)


def estimates(rows):
    params, gini, survey, corrected = [], [], [], []
    for year, row in rows.items():
        p = row.params
        params.append(latex_row([year, *[f"{p[key]:.2f}" for key in
            ("delta", "beta", "sigma", "lambda_x", "alpha", "alpha_surv", "theta_surv", "theta_est")]]))
        line = [year]
        for a, b in (row.tehran_gini, (row.survey["gini"], row.iran["gini"])):
            line.extend(f"{v:.2f}" for v in (a, b, b-a))
        gini.append(latex_row(line))
        for body, result in [(survey, row.survey), (corrected, row.iran)]:
            # Preserve the notebook's round(3) followed by two-place LaTeX formatting.
            shares = np.r_[result["deciles"], result["top5"], result["top1"]]
            body.append(latex_row([year, *[f"{v:.2f}" for v in shares.round(3)]]))
    table("table", "Annual Estimates and Pareto Tail Diagnostics for Tehran Province",
          "summary_estimates", "c*{8}{r}",
          r"""& \multicolumn{4}{c}{Reconstruction} & \multicolumn{4}{c}{Pareto diagnostics} \\
\cmidrule(lr){2-5}\cmidrule(lr){6-9}
Year & $\hat\delta$ & $\hat\beta$ & $\hat\sigma$ & $\hat\lambda_x$ &
$\hat\alpha_{\rm sales}$ & $\hat\alpha_{\rm survey}$ &
$\hat\theta_{\rm survey}$ & $\hat\theta_{\rm corrected}$ \\""", params,
          r"This table reports the annual log income regression coefficients ($\hat\delta$, "
          r"$\hat\beta$), residual standard deviation ($\hat\sigma$) and estimated population "
          r"share at or above the rent cutoff ($\hat\lambda_x$). The last four columns give "
          r"Pareto exponents for housing "
          r"($\hat\alpha$) and income ($\hat\theta$).")
    table("gini_estimation_Tehran_Iran_table_new", "Gini Coefficients Before and After Correction",
          "gini_estimation_Tehran_Iran_table", "c*{6}{r}",
          r""" & \multicolumn{3}{c}{Tehran Province} & \multicolumn{3}{c}{Iran} \\
\cmidrule(lr){2-4}\cmidrule(lr){5-7}
Year & Survey & Corrected & Gap & Survey & Corrected & Gap \\""", gini,
          r"This table reports Gini coefficients for total household income using household "
          r"weights and a 0--100 scale. The gap is the corrected Gini minus the survey Gini "
          r"before rounding.")
    headings = latex_row(["Year", "First", "Second", "Third", "Fourth", "Fifth", "Sixth",
                          "Seventh", "Eighth", "Ninth", "Tenth", "Top 5", "Top 1"])
    table("decile_income_share_surv_new", "Income Shares by Decile in Iran",
          "decile_income_share_surv", "l|*{12}{r}",
          r"& \multicolumn{12}{c}{\textbf{Using Only Household Survey Data}} \\" + "\n" + headings,
          survey + [r"\midrule", r"& \multicolumn{12}{c}{\textbf{Correcting for Top Incomes}} \\",
                    r"\midrule"] + corrected,
          "This table reports income shares in Iran by decile and for the top 5 and 1 percent "
          "of households. The rankings use total household income and household weights. "
          "All shares are percentages.", resize=True)


def coverage_table(tails, scenarios):
    body = []
    for p, g in tails.items():
        body.append(latex_row([f"P{p}", f"{g['n']:,}", *[f"{g[k]:.2f}" for k in
                                                        ("inclusive", "below", "covered")]]))
    body += [r"\midrule",
             r"\multicolumn{5}{l}{\textbf{B. National inequality under hypothetical nonresponse}} \\",
             r"& \multicolumn{2}{c}{Survey top 5\%} & \multicolumn{2}{c}{Survey top 1\%} \\",
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
             r"$m$ & Gini & Top 1\% share & Gini & Top 1\% share \\", r"\midrule"]
    for m in sorted(set(scenarios.index.get_level_values("m"))):
        values = [v for p in (95, 99) for v in scenarios.loc[(p, m)]]
        body.append(latex_row([f"{100*m:.1f}" + r"\%", *[f"{v:.2f}" for v in values]]))
    table("coverage", "Housing Expenditure Among High Earners and Sensitivity to Nonresponse",
          "tab:coverage", "crrrr",
          r"""\multicolumn{5}{l}{\textbf{A. Tehran Province survey respondents above each income cutoff}} \\
Income cutoff & Households & $X\leq\tau_x$ (\%) & $X<\tau_x$ (\%) & $X\geq\tau_x$ (\%) \\""", body,
          r"This table shows where high earners fall relative to the annual 90th percentile "
          r"of rent ($\tau_x$). Panel~A reports unweighted counts and survey-weighted percentages. "
          r"Panel~B reports national averages for 2010--2019 after assigning the indicated income "
          r"distribution to a fraction $m$ of households below $\tau_x$ in Tehran Province.")
