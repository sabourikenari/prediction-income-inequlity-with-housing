# Replication audit

This optional comparison is separate from the manuscript build. From the revision directory, run `py -3.13 E_1_run.py --audit` to update the four audit reports. The audit reads the archived notebooks, tables, figures and coverage plot. Set `PDF_PYTHON` to a separate interpreter with pypdf, pypdfium2 and Pillow if needed.

The submitted paper combines results from different runs. The revision uses the normal-draw calculation in `Codes, Version Pareto.ipynb` for the housing estimates. The name of that notebook also refers to a separate comparison in Figure 7. The benchmark estimates the housing distribution directly from transactions.

The generated [table checks](tables.txt), [annual comparison](benchmark.csv), [figure checks](figures.csv) and [threshold differences](thresholds.csv) contain the detailed results. Notebook cell indices below start at zero and count Markdown cells.

## Which estimates match

| Output | Comparison |
| --- | --- |
| Table 1 | Applying the fitted-only calculation to the older columns reproduces 68 of 70 published entries. The exceptions are the 2014 income share above the survey cutoff and the 2016 housing exponent. All six common parameters in the revised table agree with Pareto cell 117 in each year. |
| Table 2 | Fitted incomes without errors reproduce all 60 entries in Final cell 117 and 50 of the 60 published entries. The remaining differences, including gaps, are at most 0.02 points. The revision reproduces all 60 entries from Pareto cell 115 using normal draws. The mean national Gini increase is 5.87 points, compared with 5.28 averaged from the published gaps. |
| Table 3 and Figure 3 | New coverage and sensitivity results. The P90 figure matches the supplied one-percentile chart at the rendering resolution. |
| Tables A.1 to A.5 | All 210 descriptive entries match. Stata reproduces the complete eight-regression table in A.4. |
| Table A.6 | All 44 ratios match the supplied workbook and paper. This reads the workbook's saved numbers. It does not derive its 2020 entries from the 2010–19 survey extract. |
| Table A.7 and Figure 6 | All 240 income shares and the rendered benchmark quintile bars match the submission. The simulated incomes used here also generate Table 2, the P90 series of Figure 7 and the income density in Figure 5. |
| Figures A.7 and A.8 | Both use the 2019 benchmark draw. The checks compare survival probabilities with weighted household counts and inverted Pareto coefficients with an independent calculation using mean excess income. |

### Why the housing weight differs from the old column

The old column asks how much of the corrected distribution lies above the survey's income P90. Its printed annual average is 25.6%. A high-income household with modest rent counts toward that share. A household predicted to have low income in an expensive dwelling does not.

The population weight in equation (10) instead measures the fraction assigned to the high-rent component. Matching the two housing densities gives an average of 27.1%. This weight already enters the estimator. Reporting it in Table 1 corrects the description of what the estimator uses. The four Pareto exponents in the last columns are descriptive fits. The income cutoff used to fit them has no role in the benchmark.

### What changes the estimates

- The survey unit is a household, with total household income and household weights. The code retains negative incomes in the distribution when other inputs are valid and excludes zero income as in the notebook. The log regressions require positive income and rent. Each annual regression uses the upper 30% of housing ranks in Tehran Province. Log income is in real 2016 rials and log rent uses that year's nominal rent. Normalizing the regression weights to mean one preserves the fitted coefficients and reproduces the residual standard deviations.
- The model adds one independent normal error to fitted log income before exponentiation. The other provinces retain their survey incomes. The calculation preserves Tehran's total household weight and ranks the pooled records using the notebook's weighted cumulative rank at the end of each record.
- The cleaning check in Figure A.5 excludes sales more than three standard deviations from the mean within Tehran city groups defined by year, month, district, age and floor area. Sales without a usable comparison remain in the data. The annual conversion factors stay fixed. We recalculate the housing weight and retain the original normal draw on each surviving sale. The largest absolute change in the national top quintile share is 0.77 percentage points. Neither the old text's six-standard-deviation rule nor the three-standard-deviation rule recovered all archived bars.
- Figure A.3 originally used absolute residuals in 2010–14 and squared residuals in 2015–19. The first slope changes from −0.046 to −0.031 when squared. The second stays at −0.030. The panels use unweighted regressions with year effects and weighted bin means. Figure 4 uses weighted household regressions and 50 requested bins, which recover the submitted plots. Its historical horizontal label refers to house value, measured here by paid or imputed rent.
- Section 3.3 uses the same 100,761 residential sales as Table A.1 for 2019 (1398). Fixed effects for 854 four-digit postal areas explain 47.88% of the variation in total sale prices. Figure 2 selects Tehran Province in both sources. Stata ranks all five-digit areas by mean price before applying the ten-sale minimum and matching IWD household counts. Both panels use the totals for all 1,551 matched areas (95,561 sales and 43,426 household heads). Panel (a) includes 367 of these areas in the highest fifth of the original ranking. Stata checks that each set of shares sums to one over the matched areas. The audit checks the axis titles and both slopes against Section 3.3.
- The 2016 Pareto fit test in Section 5.2 uses 999 parametric bootstrap samples and refits the minimum and exponent in each sample. The test applies to Tehran residential sale prices above the cutoff for that year.
- Figure A.7 counts all households at or above each income and divides by total household weight, including households below the displayed range. Figure A.8 ranks each distribution separately and divides the mean of the top fraction by its income cutoff. It splits the cutoff weight to make the fraction exact. Table A.7 retains the notebook's convention for whole records.

## Coverage and nonresponse

Each year, the weighted rent P90 in the Tehran Province estimation sample defines the split. The survey component retains all incomes with rent strictly below that value. We verify this record by record. The price comparison in the notebook uses a strict inequality above the converted cutoff. No sale in any benchmark year equals that converted value. Survey rent ties are common. Figure 3 and Table 3 therefore distinguish strictly below, at or below and at or above.

Panel A uses annual income percentiles and pools households with their survey weights. Among 127 respondents above their year's P99 income, 14.91% fall at or below the rent cutoff. Only 11.63% are strictly below it. The two percentages differ because of ties. The share at or above is 88.37%. The opposite conditional probability in Figure 3, the share above P99 income among those with rent below the cutoff, is 0.125%. All of these statements concern survey respondents.

Panel B reallocates 0%, 0.1%, 0.5% or 1% of the weight of the retained low-rent population in Tehran. Each year's donor distribution is the household-weighted empirical distribution of survey incomes above that year's P95 or P99. The code integrates over all donor records. It holds the high-rent component, Tehran's total weight and the rest of Iran fixed, then recalculates national ranks and inequality. It verifies that zero reallocation reproduces each year's benchmark before averaging the annual estimates. These scenarios do not estimate the number of missing households or bound the effect of more extreme incomes.

## Source and rendering limits

- The 2016 population counts in `inputs/population.csv` are the nine named provinces from cell 17 of both notebooks and the residual of 79,926,270. Registry shares come from the sales data and are rounded before plotting as in the original chart.
- Figure 1(a) uses the `Figure 1a` rows on the `transaction` sheet of [HousingTransactionsComparison.xlsx](../inputs/HousingTransactionsComparison.xlsx). [C_5_international_comparison.do](../C_5_international_comparison.do) checks the calendar-year count against MRUD, verifies the population range and ratios, and writes the figures used in both documents. The audit checks each label and rate against the worksheet. The submitted panel used nine cities and different sales series, so a change in rendering is expected.
- Figure A.2 uses four sets of whiskers, quartiles and medians recovered from the original boxplot. The nonresponse workbook gives aggregated counts and cannot identify the PSU distributions. The audit checks the [PSU summaries](../inputs/psu_boxplots.csv) against the original plotting coordinates to within one millionth in graph units. This precision applies only to the plotted values. The underlying PSU records remain unavailable.
- Both heatmaps retain every displayed cell and its original position. The axis titles follow the underlying ranks. The HEIS chart groups pooled annual weighted ranks into ten groups of records. The IWD chart uses the precomputed ranks, including the original ordering of tied values and missing income coded as zero. The chart cells count records. Figure 3 and Table 3 use household weights.
- The image metric is the mean absolute difference per color channel on a 0–255 scale at 108 dpi. Zero means identical rendering at this resolution. It does not prove that the calculation or the underlying data are identical. Numerical comparisons appear separately in the other audit files.
