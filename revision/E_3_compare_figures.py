"""Read-only comparison with the submitted figures. Requires pypdf, pypdfium2 and Pillow."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import csv
import re
from PIL import ImageChops, ImageStat
from pypdf import PdfReader
import pypdfium2 as pdf

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parents[1] / "Overleaf-draft" / "6909ffb6b7e8d8433c523eb3" / "Figures"


def render(path):
    with pdf.PdfDocument(path) as doc:
        assert len(doc) == 1
        return doc[0].render(scale=1.5).to_pil().copy()


def series(path, pct):
    """Recover the six series in the submitted Matplotlib vector chart for auditing only."""
    s = PdfReader(path).pages[0].get_contents().get_data().decode("latin1")
    low, span = (2, 18) if pct == 1 else (10, 25)
    curves = re.findall(r"79\.042898 [\d.]+ m\n(?:[\d.]+ [\d.]+ l\n){9}", s)
    assert len(curves) == 6
    return [[low + (float(pt.split()[1])-52.2625)*span/332.64 for pt in line.splitlines()]
            for line in curves]


def check_psu_input(path):
    """Verify the PSU summaries against the archived boxplot coordinates."""
    data = PdfReader(path).pages[0].get_contents().get_data().decode("latin1")
    name = "psu_boxplots.csv"
    # Two horizontal whiskers then one vertical median per box.
    lines = re.findall(r"^(-?[\d.]+) [\d.]+ m (-?[\d.]+) [\d.]+ l S$", data, re.M)
    assert len(lines) == 12
    values = []
    for i in range(0, 12, 3):
        (q3, upper), (q1, lower), (median, _) = lines[i:i+3]
        # The 19.00 and 19.75 log-income ticks are 359.28 points apart.
        values.append([19 + (float(x)-128.18) * .75/359.28
                       for x in (lower, q1, median, q3, upper)])
    with (ROOT / "inputs" / name).open(encoding="utf-8") as f:
        rows = list(csv.reader(f))[1:]
    for saved, recovered in zip(rows, values, strict=True):
        for x, y in zip(saved[1:], recovered, strict=True):
            assert abs(float(x)-y) < 1e-6, (name, x, y)


def check_city_sales(path):
    """Match the labels in the new panel to workbook counts, excluding the archived series."""
    with ZipFile(ROOT / "inputs/HousingTransactionsComparison.xlsx") as book:
        strings = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
    expected = []
    for row in sheet.findall(".//{*}row"):
        values = {}
        for cell in row.findall("{*}c"):
            col = cell.get("r").rstrip("0123456789")
            if cell.get("t") == "inlineStr":
                values[col] = "".join(cell.find("{*}is").itertext())
            elif (v := cell.findtext("{*}v")) is not None:
                values[col] = strings[int(v)] if cell.get("t") == "s" else v
        if values.get("K") == "Figure 1a":
            expected.append((100 * float(values["E"]) / float(values["D"]), values["A"]))
    expected.sort()
    labels = PdfReader(path).pages[0].extract_text().splitlines()
    n = len(expected)
    assert n == 11 and labels[:n] == [f"{rate:.2f}" for rate, _ in expected], path
    assert labels[n:2*n] == [city for _, city in expected], path


def compare():
    report = []
    differences = []
    for path in sorted((ROOT / "Results/Figures").glob("*.pdf")):
        name = path.stem
        if name in ("bottom40_share_Iran", "mean_income_change_by_decile_Iran"):
            labels = PdfReader(path).pages[0].extract_text()
            assert "HEIS" in labels and ("Corrected" if name.startswith("bottom40") else "All households") in labels, name
            report.append([name, "", "New Figure A.9, shares and means checked on household records"])
            continue
        if name.startswith(("income_survival_", "income_pareto_b_")):
            # A.7 and A.8 have no submitted counterpart. E_2 checks the series.
            labels = PdfReader(path).pages[0].extract_text()
            assert "HEIS" in labels and "Corrected" in labels, name
            report.append([name, "", "New income comparison, HEIS and corrected series"])
            continue
        old = (ROOT / "coverage" if name.startswith("income_distribution_") else OLD) / path.name
        a, b = render(old), render(path)
        # Compare at the same raster dimensions even for older R/Matplotlib page boxes.
        assert max(abs(aa-bb) for aa, bb in zip(a.size, b.size)) <= 2, name
        diff = ImageChops.difference(a, b.resize(a.size))
        error = sum(ImageStat.Stat(diff).mean)/3
        reason = "Identical rendering" if not error else "Recomputed from inputs, compare rendering"
        if "residual_" in name:
            reason = "Squared errors and revised axis labels"
        elif "income_houseprice" in name or "income_tax" in name:
            data = [re.findall(r"\b\d\.\d\b", PdfReader(p).pages[0].extract_text()) for p in (old, path)]
            assert len(data[0]) == 100 and data[0] == data[1], name
            reason = "All 100 cells match, axis titles corrected"
        elif "international" in name:
            check_city_sales(path)
            reason = "All 11 urban areas and rates match 2015 workbook counts"
        elif name.startswith("A1_3_pop_trans_"):
            # Match both the units and the fitted slope to Section 3.3.
            panel = "Top" if name.endswith("_top") else "All"
            stata = (ROOT / "Results/stata.tex").read_text("utf-8")
            labels = PdfReader(path).pages[0].extract_text()
            assert "household share" in labels and "transaction share" in labels, name
            slope = re.search(r"slope=\s*([-\d.]+)", labels)
            assert slope and rf"\newcommand{{\PostalSlope{panel}}}{{{slope[1]}}}" in stata, name
            reason = f"Matched Tehran Province areas, slope {slope[1]} matches Section 3.3"
        elif "Nonresponse" in name:
            check_psu_input(old)
            reason = "Redrawn from archived vector chart summaries, no raw source"
        elif name.startswith("province_"):
            reason = "Rebuilt registry shares, population counts from notebook cell 17"
        elif "robustness_data_cleaning" in name:
            reason = "Three-SD screen with normal draws, old bars differ"
        elif "percent_Iran" in name:
            pct = int(re.search(r"by_(\d)percent", name)[1])
            for label, x, y in zip(["P80","P85","P95","P90","Pareto","HEIS"],
                                   series(old, pct), series(path, pct)):
                err = max(abs(i-j) for i,j in zip(x,y))
                differences.append([pct, label, f"{err:.6f}"])
                if label == "HEIS":
                    assert err < .00001, (label, err)
            reason = "See threshold check. P90 reuses benchmark incomes"
        if "top_rent" in name or name.startswith("income_distribution_") or (
                "quintile2_Iran" in name or "mccrary_test_income" in name):
            assert error < .1, (name, error)
        report.append([name, f"{error:.4f}", reason])
    for filename, headings, data in [
        ("figures.csv", ["figure", "mean_absolute_pixel_difference_0_to_255", "comparison"], report),
        ("thresholds.csv", ["top_percent", "series", "max_absolute_change_percentage_points"], differences),
    ]:
        with (ROOT / "validation" / filename).open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(headings)
            writer.writerows(data)
    print(f"Compared {len(report)} rendered panels including the selected P90 plot.")


if __name__ == "__main__":
    compare()
