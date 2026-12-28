# Replication for the WBER revision

Run the scripts from this directory. The [replication driver](E_1_run.py) produces 27 figure panels, 10 table files and three files of LaTeX commands in [Results](Results/). The paper reads these results from `Results/` in the manuscript directory. Appendix Table A.8 uses the postal area estimates in [stata.tex](Results/stata.tex).

## Rebuild and check

Use PowerShell with Python 3.13, Stata 17 and the data listed below.

```powershell
py -3.13 -m pip install -r requirements.txt
py -3.13 E_1_run.py --sync
py -3.13 E_2_validate.py
```

- Run `py -3.13 E_1_run.py` without options to rebuild and check the local results only. Keep Python assertions enabled.
- Add `--sync` to copy the 40 checked files into `../../Overleaf-draft/6909ffb6b7e8d8433c523eb3/Results/`. The driver verifies that the copies are identical and that `Revision.tex` references every file.
- Add `--reuse-stata` only if all seven Stata panels, the regression table, `Results/stata.tex` and `Results/city_sales.tex` are current. To run Stata separately, run `do C_1_stata.do` and `do C_5_international_comparison.do` from this directory.
- Run `py -3.13 E_2_validate.py` to check the existing files, manuscript references and copies without reestimating the results.

To compile the manuscript and response letter locally after syncing, run the following commands with latexmk and BibTeX installed.

```powershell
Push-Location ../../Overleaf-draft/6909ffb6b7e8d8433c523eb3
latexmk -pdf -interaction=nonstopmode -halt-on-error Revision.tex WBER_Response_to_Referees.tex
Pop-Location
```

## Software and data

Tested on Windows with Python 3.13.1, the packages in [requirements.txt](requirements.txt), Stata/MP 17, Arial and MiKTeX. Stata uses `reghdfe`, `ftools`, `gtools`, `binscatter`, `binscatter2`, `estout` and `labmask` from `labutil`. Set `STATA_EXE` to the Stata executable if it is outside the system path and the local installation directory `D:/Programs/STATA/`.

The default data folder is `../../Data`. Set `INEQUALITY_DATA` to its absolute path to use a different location. These data remain outside the replication package.

| File relative to the data folder | Use |
| --- | --- |
| `HIES/HIES(89-98)AggregateNEW.csv` | HEIS household incomes, rent, weights and demographics |
| `HIES/pci_pce_ratio.xlsx` | Income-to-expenditure ratios from the Table worksheet for Table A.6, including 2020 |
| `Real estate Transaction/IranHousePrice.dta` | Residential sales, conversion factors and postal-area comparisons |
| `Real estate Rent/IranHouseRent.dta` | Rent and deposit equivalents for matched groups |
| `nemone_2_darsadi_1402.csv` | Raw 2023–24 IWD sample for household counts by five-digit postal area in Figure 2 |
| `df_cleaned_refah.dta` | IWD household ranks for electronic payments (`Fy`) and reported income (`FRent`) in Figure A.6(b) |

Set `IWD_RAW` to the full path of the raw IWD CSV if it is stored separately. Stata otherwise looks in the data folder and then at `D:/nemone_2_darsadi_1402.csv`. It keeps only temporary postal-area counts for the match.

Set `IWD_FILE` to the full path of the cleaned IWD file if it is stored separately. The local fallback is `D:/df_cleaned_refah.dta`. The two saved rank variables preserve the ordering of ties.

Three descriptive inputs are included in [inputs](inputs/).

- [HousingTransactionsComparison.xlsx](inputs/HousingTransactionsComparison.xlsx) supplies sales and population for Figure 1(a). Use the `transaction` rows marked `Figure 1a` in `sample`. `Submitted` retains the earlier observations for comparison. `Unused` identifies incomplete records. The population and sales links, notes and component counts in columns M–O document the sources.
- [population.csv](inputs/population.csv) supplies the 2016 population counts for Figure A.1.
- [psu_boxplots.csv](inputs/psu_boxplots.csv) contains quartiles and whiskers read from the four box plots in Figure A.2. The script redraws the figure from these summaries. Recalculating the summaries requires the underlying primary sampling unit records.

## Find a result

| Scripts | Outputs and calculations |
| --- | --- |
| [A_1_inputs.py](A_1_inputs.py) | HEIS ranks, sales and lease samples, matched groups and price screening |
| [B_1_estimation.py](B_1_estimation.py), [B_2_analysis.py](B_2_analysis.py) | Annual regressions, housing weights, simulated incomes with normal residuals, Ginis, income shares, alternative rent cutoffs and the Pareto comparison |
| [B_3_coverage.py](B_3_coverage.py) | Figure 3 and both panels of Table 3 |
| [C_1_stata.do](C_1_stata.do) | Section 3.3 postal area regression, Figures 2, 4 and A.3, Tables A.4 and A.8 and [stata.tex](Results/stata.tex) |
| [C_2_distributions.py](C_2_distributions.py) | Figures 1(b), 5, A.4, A.7 and A.8 |
| [C_3_shares.py](C_3_shares.py) | Figures 6, 7, A.5 and A.9 |
| [C_4_descriptive.py](C_4_descriptive.py) | Figures A.1, A.2 and A.6 |
| [C_5_international_comparison.do](C_5_international_comparison.do) | Figure 1(a) and [city_sales.tex](Results/city_sales.tex) |
| [D_1_tables.py](D_1_tables.py), [D_2_numbers.py](D_2_numbers.py) | Remaining tables, the 2016 Pareto goodness-of-fit test in Section 5.2 and the statistics in [numbers.tex](Results/numbers.tex) |
| [E_1_run.py](E_1_run.py), [E_2_validate.py](E_2_validate.py) | Rebuild, validate and copy results into the manuscript directory |

Figure 1(a) uses selected urban areas with 4–17 million residents, roughly half to twice Tehran's population. Each series covers sales of new and existing homes in calendar 2015 and uses the same geographic unit for both counts. The set includes all provinces in this size range in Turkey and Spain. The other units are Tehran city, Bangkok Metropolis, Hong Kong SAR, Shenzhen municipality, Greater London and New York City. Local definitions and registration practices differ. Bangkok uses REIC estimates based on registered sales. Hong Kong excludes some subsidized transactions.

Stata checks the Tehran count against MRUD records for city 207 in province 8 from 1393/10/11 through 1394/10/10 inclusive, using the residential, area and age restrictions in Table A.1. The workbook interpolates city population between the 2011 and 2016 censuses. Rates are sales per 100 residents. The median gives each of the ten other areas equal weight. The illustration divides Tehran's unrounded rate by two-thirds to show the implication of one-third of sales going unreported. This calculation does not enter the inequality estimates.

Section 3.3 and Figure 2 use the 2019 Tehran Province sales in Table A.1. The sample includes residential units smaller than 1,000 square meters in buildings less than 70 years old. The price regression uses four-digit postal area fixed effects.

For Figure 2, Stata selects Tehran Province in `SabteAhval_provincename` and counts one IWD household head (`id == Parent_Id`) per household using the first five digits of `Dashboard_postalcode7Digits`. It ranks all five-digit sales areas by mean sale price, then retains areas with at least ten sales and a household match. Both panels divide sales and household counts by their respective totals over all matched areas. Panel (a) uses the highest fifth of the original price ranking. This comparison does not enter the inequality estimates.

Table A.8 adds the lowest fifth of the same price ranking to the two samples in Figure 2. Each regression uses one observation per matched area, an intercept and the shares calculated over all matched areas. The 2019 MRUD sales and 2023–24 IWD household counts refer to different periods.

Figure A.9 uses the same weighted household ranks as Table A.7, separately for the national survey and corrected distributions. Panel (a) sums unrounded shares for the first four deciles. For panel (b), divide each decile's weighted income total by its actual household weight. Calculate the percentage change in each mean relative to HEIS within the year, then average the ten annual changes. The national and bottom 40 percent means use all records and the first four deciles together, respectively.

To update a statistic, edit its script and run the driver again. Both LaTeX documents read the calculated values from the generated files.
