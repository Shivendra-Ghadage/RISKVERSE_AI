
"""Analyze historical feature availability by dataset and approval year."""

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

FEATURES = [
    "InitialInterestRate",
    "NaicsCode",
    "BusinessAge",
    "ProcessingMethod",
    "JobsSupported",
    "GrossApproval",
]


def is_populated(value):
    """Treat empty and whitespace-only values as missing."""
    return bool((value or "").strip())


def analyze_dataset(filename):
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    print(f"\nAnalyzing: {filename}")

    # ApprovalFY -> feature -> populated/missing counts
    yearly_stats = defaultdict(
        lambda: defaultdict(
            lambda: {"populated": 0, "missing": 0}
        )
    )

    yearly_row_counts = defaultdict(int)

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"Missing CSV headers: {filename}")

        available_columns = set(reader.fieldnames)

        if "ApprovalFY" not in available_columns:
            raise ValueError(
                f"ApprovalFY column missing in {filename}"
            )

        for feature in FEATURES:
            if feature not in available_columns:
                print(f"{feature}: NOT APPLICABLE")

        total_rows = 0

        for row in reader:
            total_rows += 1

            approval_year = (row.get("ApprovalFY") or "").strip()

            if not approval_year:
                approval_year = "<MISSING_APPROVAL_FY>"

            yearly_row_counts[approval_year] += 1

            for feature in FEATURES:
                if feature not in available_columns:
                    continue

                value = row.get(feature)

                if is_populated(value):
                    yearly_stats[approval_year][feature]["populated"] += 1
                else:
                    yearly_stats[approval_year][feature]["missing"] += 1

    print(f"Total rows: {total_rows:,}")
    print(f"Approval years found: {len(yearly_row_counts):,}")

    return {
        "filename": filename,
        "available_columns": available_columns,
        "yearly_stats": yearly_stats,
        "yearly_row_counts": yearly_row_counts,
        "total_rows": total_rows,
    }


def build_report(results):
    """Create one row per dataset, approval year and feature."""
    output_rows = []

    for result in results:
        filename = result["filename"]
        available_columns = result["available_columns"]

        for approval_year, total in sorted(
            result["yearly_row_counts"].items()
        ):
            for feature in FEATURES:

                if feature not in available_columns:
                    output_rows.append({
                        "dataset_name": Path(filename).stem,
                        "approval_year": approval_year,
                        "feature_name": feature,
                        "column_available": False,
                        "availability_status": "NOT_APPLICABLE",
                        "total_records": total,
                        "populated_count": "",
                        "missing_count": "",
                        "populated_percentage": "",
                        "missing_percentage": "",
                    })
                    continue

                stats = result["yearly_stats"][approval_year][feature]

                populated = stats["populated"]
                missing = stats["missing"]

                populated_pct = (
                    round(populated / total * 100, 2)
                    if total else 0
                )

                missing_pct = (
                    round(missing / total * 100, 2)
                    if total else 0
                )

                if populated == 0:
                    status = "NO_POPULATED_VALUES"
                elif missing == 0:
                    status = "FULLY_POPULATED"
                else:
                    status = "PARTIALLY_POPULATED"

                output_rows.append({
                    "dataset_name": Path(filename).stem,
                    "approval_year": approval_year,
                    "feature_name": feature,
                    "column_available": True,
                    "availability_status": status,
                    "total_records": total,
                    "populated_count": populated,
                    "missing_count": missing,
                    "populated_percentage": populated_pct,
                    "missing_percentage": missing_pct,
                })

    return output_rows


def print_dataset_summary(results):
    print("\n========== DATASET FEATURE SUMMARY ==========")

    for result in results:
        print(f"\n{Path(result['filename']).stem}")
        print(f"Total rows: {result['total_rows']:,}")

        for feature in FEATURES:
            if feature not in result["available_columns"]:
                print(f"{feature}: NOT APPLICABLE")
                continue

            populated = sum(
                stats[feature]["populated"]
                for stats in result["yearly_stats"].values()
            )

            missing = sum(
                stats[feature]["missing"]
                for stats in result["yearly_stats"].values()
            )

            total = populated + missing

            percentage = (
                populated / total * 100 if total else 0
            )

            print(
                f"{feature}: populated={populated:,}, "
                f"missing={missing:,}, "
                f"coverage={percentage:.2f}%"
            )

    print("\n=============================================")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = [
        analyze_dataset(filename)
        for filename in DATASET_FILES
    ]

    output_rows = build_report(results)

    output_file = (
        OUTPUT_DIR / "historical_feature_availability_report.csv"
    )

    fieldnames = [
        "dataset_name",
        "approval_year",
        "feature_name",
        "column_available",
        "availability_status",
        "total_records",
        "populated_count",
        "missing_count",
        "populated_percentage",
        "missing_percentage",
    ]

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(output_rows)

    print_dataset_summary(results)

    print("\n========== FINAL REPORT ==========")
    print(f"Report records: {len(output_rows):,}")
    print(f"Report saved: {output_file}")
    print("Original SBA datasets were not modified.")
    print("==================================")


if __name__ == "__main__":
    main()
