
"""Analyze missing-value patterns by dataset, loan status and approval year."""

import csv
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_DIR = PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

DATASET_FILES = [
    "FOIA_504_FY1991_FY2009_asof_260930.csv",
    "FOIA_504_FY2010_Present_asof_260930.csv",
    "FOIA_7a_FY1991_FY1999_asof_260930.csv",
    "FOIA_7a_FY2000_FY2009_asof_260930.csv",
    "FOIA_7a_FY2010_FY2019_asof_260930.csv",
    "FOIA_7a_FY2020_Present_asof_260930.csv",
]

ENCODING = "utf-8-sig"

ANALYSIS_FIELDS = [
    "InitialInterestRate",
    "NaicsCode",
    "FranchiseCode",
    "BusinessAge",
    "BusinessType",
    "ProcessingMethod",
    "JobsSupported",
    "GrossApproval",
    "SBAGuaranteedApproval",
    "FirstDisbursementDate",
    "PaidInFullDate",
    "ChargeOffDate",
    "ThirdPartyDollars",
    "ProjectCounty",
    "CongressionalDistrict",
]


def normalize_status(value):
    """Normalize status for grouping without changing source data."""
    return "".join((value or "").upper().split()) or "<BLANK>"


def normalize_year(value):
    return (value or "").strip() or "<MISSING_APPROVAL_FY>"


def is_missing(value):
    """Treat empty and whitespace-only strings as missing."""
    return not (value or "").strip()


def analyze_dataset(filename):
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    print(f"\nAnalyzing: {filename}")

    dataset_name = Path(filename).stem

    # Group key: (group value, feature name)
    status_stats = defaultdict(
        lambda: {"records": 0, "missing": 0}
    )

    year_stats = defaultdict(
        lambda: {"records": 0, "missing": 0}
    )

    overall_stats = defaultdict(
        lambda: {"records": 0, "missing": 0}
    )

    status_record_counts = defaultdict(int)
    year_record_counts = defaultdict(int)

    total_rows = 0

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"Missing CSV headers: {filename}")

        available_columns = set(reader.fieldnames)

        fields_to_analyze = [
            field for field in ANALYSIS_FIELDS
            if field in available_columns
        ]

        absent_fields = [
            field for field in ANALYSIS_FIELDS
            if field not in available_columns
        ]

        if absent_fields:
            print(
                "Schema-absent fields (not counted as missing): "
                + ", ".join(absent_fields)
            )

        required_columns = {"LoanStatus", "ApprovalFY"}

        missing_required = required_columns - available_columns

        if missing_required:
            raise ValueError(
                f"Required grouping columns missing: "
                f"{sorted(missing_required)}"
            )

        for row in reader:
            total_rows += 1

            status = normalize_status(row.get("LoanStatus"))
            year = normalize_year(row.get("ApprovalFY"))

            status_record_counts[status] += 1
            year_record_counts[year] += 1

            for field in fields_to_analyze:
                missing = is_missing(row.get(field))

                overall_stats[field]["records"] += 1
                status_stats[(status, field)]["records"] += 1
                year_stats[(year, field)]["records"] += 1

                if missing:
                    overall_stats[field]["missing"] += 1
                    status_stats[(status, field)]["missing"] += 1
                    year_stats[(year, field)]["missing"] += 1

    print(f"Total rows: {total_rows:,}")
    print(f"Fields analyzed: {len(fields_to_analyze)}")
    print(f"Loan status groups: {len(status_record_counts)}")
    print(f"Approval year groups: {len(year_record_counts)}")

    return {
        "dataset_name": dataset_name,
        "filename": filename,
        "total_rows": total_rows,
        "overall_stats": overall_stats,
        "status_stats": status_stats,
        "year_stats": year_stats,
        "status_record_counts": status_record_counts,
        "year_record_counts": year_record_counts,
    }


def calculate_percentage(missing, total):
    if total == 0:
        return 0.0

    return round(missing / total * 100, 2)


def write_overall_report(results):
    output_file = OUTPUT_DIR / "missing_value_overall_report.csv"
    rows = []

    for result in results:
        for field, stats in result["overall_stats"].items():
            total = stats["records"]
            missing = stats["missing"]

            rows.append({
                "dataset_name": result["dataset_name"],
                "feature_name": field,
                "total_records": total,
                "missing_count": missing,
                "populated_count": total - missing,
                "missing_percentage": calculate_percentage(
                    missing, total
                ),
            })

    write_csv(output_file, rows)
    return output_file


def write_status_report(results):
    output_file = OUTPUT_DIR / "missing_value_by_status_report.csv"
    rows = []

    for result in results:
        for (status, field), stats in result["status_stats"].items():
            total = stats["records"]
            missing = stats["missing"]

            rows.append({
                "dataset_name": result["dataset_name"],
                "loan_status": status,
                "feature_name": field,
                "total_records": total,
                "missing_count": missing,
                "populated_count": total - missing,
                "missing_percentage": calculate_percentage(
                    missing, total
                ),
            })

    write_csv(output_file, rows)
    return output_file


def write_year_report(results):
    output_file = OUTPUT_DIR / "missing_value_by_approval_year_report.csv"
    rows = []

    for result in results:
        for (year, field), stats in result["year_stats"].items():
            total = stats["records"]
            missing = stats["missing"]

            rows.append({
                "dataset_name": result["dataset_name"],
                "approval_year": year,
                "feature_name": field,
                "total_records": total,
                "missing_count": missing,
                "populated_count": total - missing,
                "missing_percentage": calculate_percentage(
                    missing, total
                ),
            })

    write_csv(output_file, rows)
    return output_file


def write_csv(output_file, rows):
    if not rows:
        raise ValueError(f"No report rows available for {output_file}")

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)


def print_summary(results):
    print("\n========== MISSING VALUE SUMMARY ==========")

    for result in results:
        print(f"\n{result['dataset_name']}")

        for field, stats in sorted(
            result["overall_stats"].items()
        ):
            total = stats["records"]
            missing = stats["missing"]

            print(
                f"{field}: missing={missing:,}/{total:,} "
                f"({calculate_percentage(missing, total):.2f}%)"
            )

    print("\n===========================================")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = [
        analyze_dataset(filename)
        for filename in DATASET_FILES
    ]

    reports = [
        write_overall_report(results),
        write_status_report(results),
        write_year_report(results),
    ]

    print_summary(results)

    print("\n========== GENERATED REPORTS ==========")

    for report in reports:
        print(report)

    print("\nOriginal SBA datasets were not modified.")
    print("No missing values were imputed or deleted.")


if __name__ == "__main__":
    main()
