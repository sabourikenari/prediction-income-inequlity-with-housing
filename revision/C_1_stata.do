* Run from revision/. No writes to the original data or figure folders.
version 17
clear all
set more off
set scheme s2color
set seed 1234
local data : environment INEQUALITY_DATA
if "`data'" == "" local data "../../Data"
capture mkdir "Results"
capture mkdir "Results/Figures"
capture mkdir "Results/Tables"

import delimited "`data'\HIES\HIES(89-98)AggregateNEW.csv",clear

keep if province==23 // Tehran province

cumul rent [aw=weight], generate(Frent) by(year) equal

gen cpi = .
replace cpi = 185.3 if year==98
replace cpi = 137.3 if year==97
replace cpi = 109.6 if year==96
replace cpi = 100.0 if year==95
replace cpi = 91.714 if year==94
replace cpi = 81.948 if year==93
replace cpi = 70.916 if year==92
replace cpi = 52.635 if year==91
replace cpi = 40.321 if year==90
replace cpi = 33.188 if year==89
replace cpi = cpi/100

replace daramad = daramad / cpi
replace ghazineh = ghazineh / cpi
replace rent = rent / cpi

gen rentperarea = rent / area
gen logdaramad = log(daramad)
gen logghazineh = log(ghazineh)
gen logrent = log(rent)
gen logrentperarea = log(rentperarea)
gen logdaramadpercapita = log(daramad/tedad)
gen logghazinehpercapita = log(ghazineh / tedad)

label variable logrent "log rent"
label variable logrentperarea "log rent per area"

keep if Frent>0.7

file open paper using "Results/stata.tex", write replace text
eststo clear
eststo: reghdfe logdaramad logrent [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace
eststo: reghdfe logdaramad logrentperarea [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace

eststo: reghdfe logdaramadpercapita logrent [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace
eststo: reghdfe logdaramadpercapita logrentperarea [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace

eststo: reghdfe logghazineh logrent [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace
eststo: reghdfe logghazineh logrentperarea [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace

eststo: reghdfe logghazinehpercapita logrent [aw=weight], absorb(year)
quietly estadd local yearfe "yes", replace
eststo: reghdfe logghazinehpercapita logrentperarea [aw=weight] , absorb(year)
quietly estadd local yearfe "yes", replace

esttab using "Results/Tables/A1_3_specifications.tex", star(* 0.1 ** 0.05 *** 0.01) label ///
	 stats(yearfe N r2_within, labels("year fixed effect" "N" "R2")) nonumbers se ///
	mgroups("log income" "log income per capita" "log expenditure" "log expenditure per capita", pattern(1 0 1 0 1 0 1 0) prefix(\multicolumn{@span}{c}{) suffix(}) span erepeat(\cmidrule(lr){@span})) nomtitles replace

* ------------------------------------------------------
reghdfe logdaramad logrent if inrange(year,89,93) [aw=weight] , absorb(year)
local coef _b["logrent"]
local se _se["logrent"]
local r2 `e(r2_within)'

file write paper "\newcommand{\PooledSlopeFirst}{" %5.3f (_b[logrent]) "}" _n
file write paper "\newcommand{\PooledFitFirst}{" %5.2f (e(r2_within)) "}" _n
binscatter2 logdaramad logrent if inrange(year,89,93) [aw=weight], absorb(year) n(50) scheme(s2color) ///
	graphregion(color(white)) name("rent1",replace)  lcolor(navy) ///
	xtitle("house value (in log)") ytitle("household income (in log)") ///
	text(19.8 18.4 "slope= `: display %5.3f `coef'' (SE= `: display %5.3f `se'')", placement(l)) ///
	text(19.5 18.4 "R2= `: display %5.2f `r2''", placement(l)) ylabel(19.5(0.5)21.5)
graph export "Results/Figures/A1_1_prediction_top_rent_first_period.pdf", name(rent1) replace

* ------------------------------------------------------
reghdfe logdaramad logrent if inrange(year,94,98) [aw=weight] , absorb(year)
local coef _b["logrent"]
local se _se["logrent"]
local r2 `e(r2_within)'

file write paper "\newcommand{\PooledSlopeSecond}{" %5.3f (_b[logrent]) "}" _n
file write paper "\newcommand{\PooledFitSecond}{" %5.2f (e(r2_within)) "}" _n
binscatter2 logdaramad logrent if inrange(year,94,98) [aw=weight], absorb(year) n(50) scheme(s2color) ///
	graphregion(color(white)) name("ren2",replace) lcolor(navy) ///
	xtitle("house value (in log)") ytitle("household income (in log)") ///
	text(19.9 18.5 "slope= `: display %5.3f `coef'' (SE= `: display %5.3f `se'')", placement(l)) ///
	text(19.6 18.5 "R2= `: display %5.2f `r2''", placement(l)) ylabel(19.5(0.5)21.5)
graph export "Results/Figures/A1_1_prediction_top_rent_second_period.pdf", name(ren2) replace

* ------------------------------------------------------
* Unweighted year-FE residual regressions, weighted bin means as in A1_1.
* The submitted first panel used abs(resid_1). The revision squares both.
reg logdaramad logrent i.year if inrange(year,89,93)
capture drop resid_1
predict resid_1, resid

capture drop resid_1_sq
gen resid_1_sq = resid_1^2
reghdfe resid_1_sq logrent if inrange(year,89,93) , absorb(year) vce(robust)
local coef _b["logrent"]
local se _se["logrent"]

file write paper "\newcommand{\ResidualSlopeFirst}{" %5.3f (_b[logrent]) "}" _n
binscatter2 resid_1_sq logrent if inrange(year,89,93) [aw=weight], n(500) scheme(s2color)  ///
	graphregion(color(white)) name("res1",replace)  lcolor(navy)  ///
	xtitle("log housing expenditure") ytitle("squared log income residual") ///
	text(0.35 18.4 "slope= `: display %5.3f `coef'' (SE= `: display %5.3f `se'')", placement(l)) yscale(range(0 1.3)) ylabel(0(0.3)1.2)
graph export "Results/Figures/A1_1_prediction_residual_first_period.pdf", name(res1) replace

** right panel
reg logdaramad logrent i.year if inrange(year,94,98), robust
capture drop resid_2
predict resid_2, resid
capture drop resid_2_sq
gen resid_2_sq = resid_2^2

reghdfe resid_2_sq logrent if inrange(year,94,98) , absorb(year) vce(robust)
local coef _b["logrent"]
local se _se["logrent"]

file write paper "\newcommand{\ResidualSlopeSecond}{" %5.3f (_b[logrent]) "}" _n
binscatter2 resid_2_sq logrent if inrange(year,94,98) [aw=weight], n(500) scheme(s2color) ///
	graphregion(color(white)) name("res2",replace) lcolor(navy)  ///
	xtitle("log housing expenditure") ytitle("squared log income residual") ///
	text(0.35 18.5 "slope= `: display %5.3f `coef'' (SE= `: display %5.3f `se'')", placement(l)) yscale(range(0 1.3)) ylabel(0(0.3)1.2)
graph export "Results/Figures/A1_1_prediction_residual_second_period.pdf", name(res2) replace

* Figure 2. Count IWD household heads by the first five postal digits.
* Use the province field, as in the other Tehran Province IWD extract.
local iwd_raw : environment IWD_RAW
if "`iwd_raw'" == "" {
    local iwd_raw "`data'/nemone_2_darsadi_1402.csv"
    if !fileexists("`iwd_raw'") local iwd_raw "D:/nemone_2_darsadi_1402.csv"
}
import delimited using "`iwd_raw'", clear varnames(1) case(lower) encoding(utf8) ///
    colrange(1:10) stringcols(1 2 8)
keep if sabteahval_provincename == "تهران" & id == parent_id & !missing(id)
isid id
drop if missing(dashboard_postalcode7digits)
assert strlen(dashboard_postalcode7digits) == 7 & !missing(real(dashboard_postalcode7digits))
gen long region = real(substr(dashboard_postalcode7digits, 1, 5))
contract region, freq(pop_count)
tempfile iwd_areas
save "`iwd_areas'"

use "`data'\Real estate Transaction\IranHousePrice.dta", clear

* Use the 2019 Tehran Province sales sample from A_1_inputs.py (Table A.1).
keep if prov == 8 & usingType == 1 & area < 1000 & age < 70
gen int yearJalali = real(substr(dateShamsi, 1, 4))
keep if yearJalali == 1398
replace totalPrice = totalPrice / 10000
tostring postalCode, gen(loc) format(%10.0f)

* Section 3.3. The R-squared is the share of total sale price variation
* explained by differences in mean prices across four-digit postal areas.
* Use all eligible sales before the five-digit area filters for Figure 2.
gen int region4 = real(substr(loc,1,4))
quietly reg totalPrice i.region4 if yearJalali==1398
display "Four-digit area fixed effects: N = " e(N) ", areas = " e(df_m)+1 ///
    ", R-squared = " %10.8f e(r2) ", adjusted R-squared = " %10.8f e(r2_a)
file write paper "\newcommand{\PostalSales}{" %7.0fc (e(N)) "}" _n
file write paper "\newcommand{\PostalPriceShare}{" %5.2f (100*e(r2)) "}" _n

* Rank all five-digit areas before the ten-sale minimum and the IWD match.
gen long region = real(substr(loc,1,5))
collapse (count) trans_count=id (mean) totalPrice, by(region)
sort totalPrice region
gen rank_price = _n / _N
keep if trans_count >= 10
merge 1:1 region using "`iwd_areas'", keep(match) nogen

* Both panels use the same matched-area totals, including in the top fifth.
assert !missing(region, trans_count, pop_count) & trans_count >= 10 & pop_count > 0
egen double matched_sales = total(trans_count)
egen double matched_households = total(pop_count)
display "Matched areas: " _N ", sales: " matched_sales[1] ", IWD households: " matched_households[1]
gen double trans_share = trans_count / matched_sales
gen double pop_share = pop_count / matched_households
foreach share in trans_share pop_share {
    quietly summarize `share', meanonly
    assert abs(r(sum) - 1) < 1e-10
}

* Table A.8 uses the same shares and original area ranks as Figure 2.
quietly regress trans_share pop_share if rank_price <= .2
file write paper "\newcommand{\MatchedBottomAreas}{" %3.0f (e(N)) "}" _n
file write paper "\newcommand{\PostalSlopeBottom}{" %5.3f (_b[pop_share]) "}" _n
quietly summarize pop_share if rank_price <= .2, meanonly
file write paper "\newcommand{\PostalHouseholdsBottom}{" %4.1f (100*r(sum)) "}" _n
quietly summarize trans_share if rank_price <= .2, meanonly
file write paper "\newcommand{\PostalSalesBottom}{" %4.1f (100*r(sum)) "}" _n
quietly summarize pop_share if rank_price >= .8, meanonly
file write paper "\newcommand{\PostalHouseholdsTop}{" %4.1f (100*r(sum)) "}" _n
quietly summarize trans_share if rank_price >= .8, meanonly
file write paper "\newcommand{\PostalSalesTop}{" %4.1f (100*r(sum)) "}" _n

reg trans_share pop_share
file write paper "\newcommand{\MatchedAreas}{" %6.0fc (e(N)) "}" _n
file write paper "\newcommand{\PostalSlopeAll}{" %5.3f (_b[pop_share]) "}" _n
local coef _b["pop_share"]
binscatter trans_share pop_share, name("a",replace) n(30) ///
        graphregion(color(white)) lcolor(navy) ///
        xtitle("household share") ytitle("transaction share") ///
        text(0.0004 0.0015 "slope= `: display %5.3f `coef''", placement(l) size(medthick)) ///
        legend(off)
graph addplot function y=x, range(0 0.004) lcolor(dkorange) lpattern(dash) lwidth(thick)
graph export "Results/Figures/A1_3_pop_trans_all.pdf", name(a) replace

reg trans_share pop_share if rank_price>=0.8
file write paper "\newcommand{\MatchedTopAreas}{" %3.0f (e(N)) "}" _n
file write paper "\newcommand{\PostalSlopeTop}{" %5.3f (_b[pop_share]) "}" _n
local coef _b["pop_share"]
binscatter trans_share pop_share if rank_price>=0.8, name("b",replace) n(30) ///
        graphregion(color(white)) lcolor(navy) ///
        xtitle("household share") ytitle("transaction share") ///
        text(0.0004 0.0015 "slope= `: display %5.3f `coef''", placement(l) size(medthick)) ///
        legend(off)
graph addplot function y=x, range(0 0.0022) lcolor(dkorange) lpattern(dash) lwidth(thick)
graph export "Results/Figures/A1_3_pop_trans_top.pdf", name(b) replace
file close paper
