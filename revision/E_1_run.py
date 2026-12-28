"""Run from any folder with Python. Use --sync to refresh the paper after validation."""
import argparse
import os
import shutil
import subprocess
import sys

from A_1_inputs import HERE, RESULTS, IWD, prepare, survey, housing
from B_1_estimation import waves
from B_2_analysis import estimate
from B_3_coverage import coverage, sensitivity
from C_2_distributions import housing_tail, housing_density, income_density, income_tails
from C_3_shares import quintiles, top_shares, bottom_forty_panels
from C_4_descriptive import heatmaps, province_shares, nonresponse
from D_1_tables import annual_data, income_expenditure, estimates, coverage_table
from D_2_numbers import write_numbers


def run_stata(script):
    """Run one of the replication do-files from the revision directory."""
    default = shutil.which("StataMP-64") or "D:/Programs/STATA/StataMP-64.exe"
    exe = os.environ.get("STATA_EXE", default)
    flags = ["/e", "do"] if os.name == "nt" else ["-b", "do"]
    log = (HERE / script).with_suffix(".log")
    if log.exists():
        log.unlink()
    startup = None
    if os.name == "nt":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
    subprocess.run([exe, *flags, script], check=True, cwd=HERE, timeout=600,
                   startupinfo=startup, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not log.exists() or not log.read_text(errors="replace").rstrip().endswith("end of do-file"):
        raise RuntimeError(f"Stata batch job failed. See {log}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-stata", action="store_true",
                        help="Use the already generated Stata panels, regression table and coefficients.")
    parser.add_argument("--audit", action="store_true", help="Compare against both notebooks and old PDFs.")
    parser.add_argument("--sync", action="store_true", help="Validate the build, then refresh the paper's Results folder.")
    args = parser.parse_args()
    prepare()
    if not IWD.exists():
        raise FileNotFoundError("Set IWD_FILE to the de-identified df_cleaned_refah.dta input.")
    if not args.reuse_stata:
        for script in ("C_1_stata.do", "C_5_international_comparison.do"):
            print(f"Running {script}", flush=True)
            run_stata(script)
    print("Preparing household records, sales and leases", flush=True)
    survey_data = survey()
    sales, leases, ratios, counts = housing()
    annual_data(survey_data, sales, leases, ratios)
    income_expenditure()
    heatmaps(survey_data)
    population_share = province_shares(counts)
    nonresponse()
    print("Estimating annual distributions", flush=True)
    rows = estimate(waves(survey_data, sales, ratios), len(survey_data))
    estimates(rows)
    quintiles(rows)
    quintiles(rows, cleaned=True)
    top_shares(rows)
    bottom_forty_panels(rows)
    housing_tail(rows[2016].wave)
    housing_density(rows[2019])
    income_density(rows[2019])
    income_tails(rows[2019])
    print("Computing observed coverage and nonresponse scenarios", flush=True)
    n, tails = coverage(rows)
    scenarios = sensitivity(rows)
    coverage_table(tails, scenarios)
    write_numbers(rows, n, tails, scenarios, counts, population_share)
    from E_2_validate import check, check_estimates, sync, audit_estimates
    check()
    check_estimates(rows)
    if args.audit:
        audit_estimates(rows)
        python = os.environ.get("PDF_PYTHON", sys.executable)
        subprocess.run([python, str(HERE / "E_3_compare_figures.py")], check=True)
    if args.sync:
        sync()
        from E_2_validate import verify_references
        verify_references()
    print(f"Paper outputs in {RESULTS}")


if __name__ == "__main__":
    main()
