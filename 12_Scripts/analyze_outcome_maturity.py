
import csv
from pathlib import Path
from collections import defaultdict


# ============================================================
# RISKVERSE AI
# DQ-006: Outcome Status Distribution & Cohort Analysis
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

EXPECTED_OUTCOMES = {
    "504": {"CHGOFF": 11788, "PIF": 115932},
    "7A": {"CHGOFF": 222294, "PIF": 1189078},
}

STATUS_COLUMNS = [
    "CHGOFF",
    "PIF",
    "EXEMPT",
    "CANCLD",
    "COMMIT",
    "NOT_FUNDED",
    "CLOSED",
    "BLANK",
    "OTHER",
]


def normalize_status(value):
    value = (value or "").strip().upper()

    if not value:
        return "BLANK"

    normalized = "".join(value.split())

    status_mapping = {
        "CHGOFF": "CHGOFF",
        "PIF": "PIF",
        "CANCLD": "CANCLD",
        "EXEMPT": "EXEMPT",
        "COMMIT": "COMMIT",
        "NOTFUNDED": "NOT_FUNDED",
        "CLOSED": "CLOSED",
    }

    return status_mapping.get(normalized, "OTHER")


def identify_program(filename):
    return "504" if "504" in filename else "7A"


def identify_year(value):
    value = (value or "").strip()

    if not value:
        return "MISSING"

    if not value.isdigit():
        return "INVALID"

    return value


def year_sort_key(year):
    if year in ("MISSING", "INVALID"):
        return (1, year)

    return (0, int(year))


def create_group():
    return {
        "TotalRecords": 0,
        "StatusCounts": defaultdict(int),
    }


def analyze_file(file_path, yearly_data, program_totals):
    program = identify_program(file_path.name)

    total_rows = 0
    missing_years = 0
    invalid_years = 0

    print(f"\nAnalyzing: {file_path.name}")

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "ApprovalFY",
            "LoanStatus",
        }

        actual_columns = set(reader.fieldnames or [])
        missing_columns = required_columns - actual_columns

        if missing_columns:
            raise ValueError(
                f"Missing columns in {file_path.name}: "
                f"{sorted(missing_columns)}"
            )

        for row in reader:
            total_rows += 1

            year = identify_year(row.get("ApprovalFY"))
            status = normalize_status(row.get("LoanStatus"))

            if year == "MISSING":
                missing_years += 1

            elif year == "INVALID":
                invalid_years += 1

            yearly_key = (program, year)

            if yearly_key not in yearly_data:
                yearly_data[yearly_key] = create_group()

            yearly_data[yearly_key]["TotalRecords"] += 1

            yearly_data[yearly_key]["StatusCounts"][status] += 1

            program_totals[program]["TotalRecords"] += 1
            program_totals[program]["StatusCounts"][status] += 1

    print(f"Program       : {program}")
    print(f"Total records : {total_rows:,}")
    print(f"Missing years : {missing_years:,}")
    print(f"Invalid years : {invalid_years:,}")

    if missing_years or invalid_years:
        raise ValueError(
            f"Invalid ApprovalFY values detected in {file_path.name}"
        )


def build_report_row(program, year, group):
    total = group["TotalRecords"]
    counts = group["StatusCounts"]

    row = {
        "Program": program,
        "ApprovalFY": year,
        "TotalRecords": total,
    }

    for status in STATUS_COLUMNS:
        row[status] = counts.get(status, 0)

    charge_off = counts.get("CHGOFF", 0)
    paid_in_full = counts.get("PIF", 0)
    exempt = counts.get("EXEMPT", 0)

    cancelled = counts.get("CANCLD", 0)

    undisbursed = (
        counts.get("COMMIT", 0)
        + counts.get("NOT_FUNDED", 0)
    )

    closed = counts.get("CLOSED", 0)

    blank = counts.get("BLANK", 0)
    other = counts.get("OTHER", 0)

    resolved = charge_off + paid_in_full

    excluded = cancelled + undisbursed + closed

    non_exempt_unclassified = blank + other

    row["ResolvedOutcomes"] = resolved
    row["UnresolvedEXEMPT"] = exempt
    row["CancelledRecords"] = cancelled
    row["UndisbursedRecords"] = undisbursed
    row["OtherClosedRecords"] = closed

    row["BlankOrOtherRecords"] = non_exempt_unclassified

    row["ResolvedOutcomePct"] = round(
        resolved / total * 100, 4
    ) if total else 0

    row["EXEMPTPct"] = round(
        exempt / total * 100, 4
    ) if total else 0

    row["ExcludedStatusPct"] = round(
        excluded / total * 100, 4
    ) if total else 0

    row["CandidateChargeOffRatePct"] = round(
        charge_off / resolved * 100, 4
    ) if resolved else None

    return row


def build_yearly_report(yearly_data):
    results = []

    for (program, year), group in sorted(
        yearly_data.items(),
        key=lambda item: (
            item[0][0],
            year_sort_key(item[0][1])
        )
    ):
        results.append(
            build_report_row(program, year, group)
        )

    return results


def build_program_summary(program_totals):
    results = []

    for program in sorted(program_totals):
        group = program_totals[program]

        results.append(
            build_report_row(program, "ALL_YEARS", group)
        )

    return results


def validate_results(program_totals):
    print("\n" + "=" * 70)
    print("PROGRAM RECONCILIATION")
    print("=" * 70)

    for program in sorted(EXPECTED_TOTALS):
        actual = program_totals[program]

        checks = {
            "TotalRecords": (
                actual["TotalRecords"],
                EXPECTED_TOTALS[program]
            ),
            "CHGOFF": (
                actual["StatusCounts"].get("CHGOFF", 0),
                EXPECTED_OUTCOMES[program]["CHGOFF"]
            ),
            "PIF": (
                actual["StatusCounts"].get("PIF", 0),
                EXPECTED_OUTCOMES[program]["PIF"]
            ),
        }

        print(f"\nProgram: {program}")

        for label, (actual_value, expected_value) in checks.items():
            status = (
                "PASS"
                if actual_value == expected_value
                else "FAIL"
            )

            print(
                f"{label}: {actual_value:,} "
                f"| Expected: {expected_value:,} "
                f"| {status}"
            )

            if status == "FAIL":
                raise ValueError(
                    f"Reconciliation failed: {program} - {label}"
                )

    print("\nAll reconciliation checks passed.")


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


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    yearly_data = {}

    program_totals = defaultdict(create_group)

    print("=" * 70)
    print("RISKVERSE AI")
    print("DQ-006: Outcome Status Distribution Analysis")
    print("=" * 70)

    for filename in SOURCE_FILES:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Source dataset not found: {file_path}"
            )

        analyze_file(
            file_path,
            yearly_data,
            program_totals
        )

    validate_results(program_totals)

    yearly_results = build_yearly_report(yearly_data)

    summary_results = build_program_summary(program_totals)

    yearly_report = (
        OUTPUT_DIR / "program_yearly_status_distribution.csv"
    )

    summary_report = (
        OUTPUT_DIR / "program_status_distribution_summary.csv"
    )

    write_report(yearly_report, yearly_results)
    write_report(summary_report, summary_results)

    print("\n" + "=" * 70)
    print("PROGRAM STATUS SUMMARY")
    print("=" * 70)

    for row in summary_results:
        print(f"\nProgram: {row['Program']}")
        print(f"Total records: {row['TotalRecords']:,}")
        print(f"CHGOFF: {row['CHGOFF']:,}")
        print(f"PIF: {row['PIF']:,}")
        print(f"EXEMPT: {row['EXEMPT']:,}")
        print(f"CANCLD: {row['CANCLD']:,}")
        print(f"COMMIT: {row['COMMIT']:,}")
        print(f"NOT FUNDED: {row['NOT_FUNDED']:,}")
        print(f"CLOSED: {row['CLOSED']:,}")
        print(f"Blank: {row['BLANK']:,}")
        print(f"Other: {row['OTHER']:,}")
        print(
            f"Resolved outcome coverage: "
            f"{row['ResolvedOutcomePct']:.4f}%"
        )
        print(
            f"Unresolved EXEMPT share: "
            f"{row['EXEMPTPct']:.4f}%"
        )

    print("\n" + "=" * 70)
    print("REPORTS GENERATED")
    print("=" * 70)

    print(f"Yearly report: {yearly_report}")
    print(f"Summary report: {summary_report}")

    print(f"Yearly records: {len(yearly_results)}")
    print(f"Summary records: {len(summary_results)}")

    print("\nDQ-006 Step 3 completed successfully.")


if __name__ == "__main__":
    main()

