"""Input preparation for the paper. All paths are relative to this project."""
from pathlib import Path
import os
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DATA = Path(os.environ.get("INEQUALITY_DATA", PROJECT / "Data"))
PAPER = PROJECT / "Overleaf-draft" / "6909ffb6b7e8d8433c523eb3"
RESULTS = HERE / "Results"
FIGURES = RESULTS / "Figures"
TABLES = RESULTS / "Tables"
CHECKS = HERE / "validation"
HEIS = DATA / "HIES" / "HIES(89-98)AggregateNEW.csv"
SALES = DATA / "Real estate Transaction" / "IranHousePrice.dta"
LEASES = DATA / "Real estate Rent" / "IranHouseRent.dta"
IWD = Path(os.environ.get("IWD_FILE", DATA / "df_cleaned_refah.dta"))
if "IWD_FILE" not in os.environ and not IWD.exists():
    IWD = Path("D:/df_cleaned_refah.dta")  # local output of A1_2_Refah_sample.do
YEARS = range(2010, 2020)
SEED = 1234
CPI = dict(zip(YEARS, np.array([33.188, 40.321, 52.635, 70.916, 81.948,
                                91.714, 100, 109.6, 137.3, 185.3]) / 100))
RATES = dict(zip(YEARS, (1 + np.array([14, 15, 15, 15, 22, 20, 15, 15, 15, 18])/100)**(1/12)-1))


def prepare():
    for folder in (FIGURES, TABLES, CHECKS):
        folder.mkdir(exist_ok=True, parents=True)


def survey():
    """Final cells 42–47. Household income, real 2016 rials, nominal monthly rent."""
    d = pd.read_csv(HEIS)
    d["province"] = d.household.astype(str).str[1:3].astype(int)
    d["year"] += 1921
    d["income"] = d.Daramad / d.year.map(CPI)
    d["spending"] = d.GHazineh / d.year.map(CPI)
    d["tie"] = np.random.RandomState(SEED).uniform(size=len(d))
    for value, name in (("income", "fy"), ("rent", "fx")):
        d.sort_values(["year", "province", value, "tie"], inplace=True)
        weights = d.groupby(["year", "province"]).weight
        d[name] = weights.cumsum() / weights.transform("sum")
    return d


def registry(path, fields):
    """Use numeric codes in the supplied Stata files to limit memory use."""
    cols = ["dateShamsi", "prov", "city", "district", "age", "area", *fields]
    d = pd.read_stata(path, columns=cols, convert_categoricals=False)
    if path == SALES:
        d = d[(d.usingType == 1) & (d.area < 1000) & (d.age < 70)].copy()
    else:
        d = d[(d.prov == 8) & (d.area > 15) & (d.area < 1000) & (d.age < 100)].copy()
    dates = d.pop("dateShamsi")
    d["year"] = dates.str[:4].astype("int16") + 621
    d["month"] = dates.str[5:7].astype("int8")
    return d[d.year.isin(YEARS)].copy()


def property_cells(d, extended=False):
    """The outlier screen uses wider bands than the rent matching step."""
    area = [0, 50, 80, 100, 130] + ([200] if extended else [])
    age = [0, 3, 7, 13, 20] + ([40, 100] if extended else [])
    return [d.year, d.month, d.district,
            pd.cut(d.area, area, right=False, labels=False).rename("area_bin"),
            pd.cut(d.age, age, right=False, labels=False).rename("age_bin")]


def housing():
    """Final cells 52–69. Rebuild matched groups without writing to data/."""
    sales = registry(SALES, ["id", "usingType", "totalPrice", "price", "postalCode"])
    province_counts = sales.loc[sales.year == 2016, "prov"].value_counts(normalize=True)
    sales = sales[sales.prov == 8].copy()  # Tehran Province
    sales["totalPrice"] /= 10000
    sales["price"] /= 10000
    sales.sort_values("totalPrice", kind="stable", inplace=True)
    city = sales[sales.city == 207]
    groups = city.groupby(property_cells(city, extended=True)).totalPrice
    sales["z"] = (city.totalPrice - groups.transform("mean")).abs() / groups.transform("std")
    leases = registry(LEASES, ["ejareh", "rahn"])
    leases["deposit"] = (leases.ejareh / leases.year.map(RATES) + leases.rahn) / 1e7
    leases = leases[leases.deposit != leases.groupby("year").deposit.transform("max")]
    prices = city.groupby(property_cells(city)).agg(value=("totalPrice", "mean"), n=("price", "count"))
    rents = leases.groupby(property_cells(leases)).agg(deposit=("deposit", "mean"), m=("rahn", "count"))
    cells = prices[prices.n >= 10].join(rents[rents.m >= 10], how="inner").dropna()
    cells["ratio"] = cells.value / cells.deposit
    matched = []
    for year, g in cells.groupby(level="year"):
        matched.append([year, np.average(g.ratio, weights=g.n), *g.ratio.quantile([.1, .5, .9]),
                        len(g), int(g.value.median()), int(g.deposit.median())])
    ratios = pd.DataFrame(matched, columns=["year", "ratio", "p10", "p50", "p90",
                                            "groups", "median_price", "median_deposit"]).set_index("year")
    assert list(ratios.index) == list(YEARS)
    return sales, leases, ratios, province_counts
