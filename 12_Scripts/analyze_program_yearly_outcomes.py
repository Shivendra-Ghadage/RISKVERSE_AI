
import csv
from pathlib import Path
from collections import defaultdict


# ============================================================
# RISKVERSE AI
# DQ-006: Historical Approval Year Analysis
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = (
    PROJECT_ROOT
    / "02_Data"
    / "01_Original"
    / "credit_risk"
)

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"


SOURCE_FILES = [
    "FOIA_504_FY1991_FY2009_asof_260930.csv",
    "FOIA_504_FY2010_Present_asof_260930.csv",
    "FOIA_7a_FY1991_FY1999_asof_260930.csv",
    "FOIA_7a_FY2000_FY2009_asof_260930.csv",
    "FOIA_7a_FY2010_FY2019_asof_260930.csv",
    "FOIA_7a_FY2020_Present_asof_260930.csv",
]

EXPECTED_TOTALS = {
    "504": 230665,
    "7A": 1976761,
}

EXPECTED_PROGRAM_OUTCOMES = {
    "504": {"CHGOFF": 11788, "PIF": 115932},
    "7A": {"CHGOFF": 222294, "PIF": 1189078},
}


def normalize_status(value):
    value = (value or "").strip().upper()
    return "".join(value.split())


def identify_program(filename):
    return "504" if "504" in filename else "7A"


def identify_year(value):
    value = (value or "").strip()

    if not value:
        return "MISSING"

    if not value.isdigit():
        return "INVALID"

    return value


def sort_year(year):
    if year in ("MISSING", "INVALID"):
        return (1, year)

    return (0, int(year))


def analyze_source_file(file_path, yearly_data, program_totals):
    program = identify_program(file_path.name)

    total_rows = 0
    missing_year_rows = 0
    invalid_year_rows = 0

    print(f"\nAnalyzing: {file_path.name}")

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "ApprovalFY",
            "LoanStatus"
        }

        actual_columns = set(reader.fieldnames or [])
        missing_columns = required_columns - actual_columns

        if missing_columns:
            raise ValueError(
                f"Missing required columns in {file_path.name}: "
                f"{sorted(missing_columns)}"
            )

        for row in reader:
            total_rows += 1

            year = identify_year(row.get("ApprovalFY"))
            status = normalize_status(row.get("LoanStatus"))

            if year == "MISSING":
                missing_year_rows += 1

            elif year == "INVALID":
                invalid_year_rows += 1

            key = (program, year)

            yearly_data[key]["TotalRecords"] += 1

            if status:
                yearly_data[key]["StatusCounts"][status] += 1

            if status == "CHGOFF":
                yearly_data[key]["CHGOFF"] += 1

            elif status == "PIF":
                yearly_data[key]["PIF"] += 1

            program_totals[program]["TotalRecords"] += 1

            if status == "CHGOFF":
                program_totals[program]["CHGOFF"] += 1

            elif status == "PIF":
                program_totals[program]["PIF"] += 1

    print(f"Program          : {program}")
    print(f"Total records    : {total_rows:,}")
    print(f"Missing years    : {missing_year_rows:,}")
    print(f"Invalid years    : {invalid_year_rows:,}")


def build_yearly_report(yearly_data):
    results = []

    for (program, year), values in sorted(
        yearly_data.items(),
        key=lambda item: (item[0][0], sort_year(item[0][1]))
    ):
        total = values["TotalRecords"]
        charge_off = values["CHGOFF"]
        paid_in_full = values["PIF"]

        eligible = charge_off + paid_in_full
        excluded = total - eligible

        rate = (
            charge_off / eligible * 100
            if eligible else 0
        )

        results.append({
            "Program": program,
            "ApprovalFY": year,
            "TotalRecords": total,
            "CHGOFF": charge_off,
            "PIF": paid_in_full,
            "CandidateEligibleRecords": eligible,
            "ExcludedRecords": excluded,
            "CandidateChargeOffRatePct": round(rate, 4),
        })

    return results


def build_summary_report(yearly_results):
    summary = defaultdict(lambda: {
        "TotalRecords": 0,
        "CHGOFF": 0,
        "PIF": 0,
        "CandidateEligibleRecords": 0,
        "ExcludedRecords": 0,
    })

    for row in yearly_results:
        program = row["Program"]

        for field in summary[program]:
            summary[program][field] += row[field]

    results = []

    for program in sorted(summary):
        values = summary[program]

        eligible = values["CandidateEligibleRecords"]

        rate = (
            values["CHGOFF"] / eligible * 100
            if eligible else 0
        )

        results.append({
            "Program": program,
            **values,
            "CandidateChargeOffRatePct": round(rate, 4),
        })

    return results


def write_report(file_path, rows):
    if not rows:
        raise ValueError(f"No report records to write: {file_path}")

    with file_path.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)


def validate_results(program_totals):
    print("\n" + "=" * 70)
    print("RECONCILIATION VALIDATION")
    print("=" * 70)

    for program in sorted(EXPECTED_TOTALS):
        actual = program_totals[program]

        expected_total = EXPECTED_TOTALS[program]

        expected_charge_off = (
            EXPECTED_PROGRAM_OUTCOMES[program]["CHGOFF"]
        )

        expected_pif = EXPECTED_PROGRAM_OUTCOMES[program]["PIF"]

        checks = {
            "Total records": (
                actual["TotalRecords"],
                expected_total
            ),
            "CHGOFF": (
                actual["CHGOFF"],
                expected_charge_off
            ),
            "PIF": (
                actual["PIF"],
                expected_pif
            ),
        }

        print(f"\nProgram: {program}")

        for label, (actual_value, expected_value) in checks.items():
            status = "PASS" if actual_value == expected_value else "FAIL"

            print(
                f"{label}: {actual_value:,} "
                f"| Expected: {expected_value:,} "
                f"| {status}"
            )

            if status == "FAIL":
                raise ValueError(
                    f"Reconciliation failed for {program}: {label}"
                )

    print("\nAll reconciliation checks passed.")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    yearly_data = defaultdict(lambda: {
        "TotalRecords": 0,
        "CHGOFF": 0,
        "PIF": 0,
        "StatusCounts": defaultdict(int),
    })

    program_totals = defaultdict(lambda: {
        "TotalRecords": 0,
        "CHGOFF": 0,
        "PIF": 0,
    })

    print("=" * 70)
    print("RISKVERSE AI")
    print("DQ-006: Historical Approval Year Analysis")
    print("=" * 70)

    for filename in SOURCE_FILES:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Source dataset not found: {file_path}"
            )

        analyze_source_file(
            file_path,
            yearly_data,
            program_totals
        )

    validate_results(program_totals)

    yearly_results = build_yearly_report(yearly_data)
    summary_results = build_summary_report(yearly_results)

    yearly_report = (
        OUTPUT_DIR / "program_yearly_outcomes_report.csv"
    )

    summary_report = (
        OUTPUT_DIR / "program_yearly_outcomes_summary.csv"
    )

    write_report(yearly_report, yearly_results)
    write_report(summary_report, summary_results)

    print("\n" + "=" * 70)
    print("YEARLY ANALYSIS SUMMARY")
    print("=" * 70)

    for row in yearly_results:
        print(
            f"{row['Program']} | "
            f"FY {row['ApprovalFY']} | "
            f"Total: {row['TotalRecords']:,} | "
            f"CHGOFF: {row['CHGOFF']:,} | "
            f"PIF: {row['PIF']:,} | "
            f"Rate: {row['CandidateChargeOffRatePct']:.4f}%"
        )

    print("\n" + "=" * 70)
    print("REPORTS GENERATED")
    print("=" * 70)

    print(f"Yearly report: {yearly_report}")
    print(f"Summary report: {summary_report}")

    print(f"\nYearly report records: {len(yearly_results)}")
    print(f"Summary report records: {len(summary_results)}")

    print("\nDQ-006 Step 2 completed successfully.")


if __name__ == "__main__":
    main()
