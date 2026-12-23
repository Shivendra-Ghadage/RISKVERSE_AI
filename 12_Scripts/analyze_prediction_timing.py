
"""Analyze feature availability and event timing across SBA datasets."""

import csv
from collections import Counter
from datetime import datetime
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
DATE_FORMAT = "%Y-%m-%d"

TIMING_FIELDS = [
    "ApprovalDate",
    "FirstDisbursementDate",
    "InitialInterestRate",
    "JobsSupported",
    "LoanStatus",
    "PaidInFullDate",
    "ChargeOffDate",
    "GrossChargeOffAmount",
]

FIELD_INTERPRETATIONS = {
    "ApprovalDate": "Approval event date; candidate reference point",
    "FirstDisbursementDate": "Potentially post-approval event",
    "InitialInterestRate": "Rate recorded at approval; timing requires verification",
    "JobsSupported": "Lender-reported; measurement timing unknown",
    "LoanStatus": "Current outcome/status; target-related field",
    "PaidInFullDate": "Post-approval outcome date",
    "ChargeOffDate": "Post-approval adverse outcome date",
    "GrossChargeOffAmount": "Outcome-related amount",
}


def parse_date(value):
    value = (value or "").strip()

    if not value:
        return None

    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        return None


def analyze_dataset(filename):
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    field_stats = {
        field: {
            "column_available": False,
            "populated": 0,
            "missing": 0,
            "availability_status": "NOT_APPLICABLE",
        }
        for field in TIMING_FIELDS
    }

    chronology = Counter()
    status_counts = Counter()
    total_rows = 0

    print(f"\nAnalyzing: {filename}")

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"Missing CSV headers: {filename}")

        available_columns = set(reader.fieldnames)

        for field in TIMING_FIELDS:
            if field in available_columns:
                field_stats[field]["column_available"] = True
                field_stats[field]["availability_status"] = "AVAILABLE"

        required_for_timing = {
            "ApprovalDate",
            "AsOfDate",
        }

        missing_required = required_for_timing - available_columns

        if missing_required:
            raise ValueError(
                f"{filename} is missing required timing columns: "
                f"{sorted(missing_required)}"
            )

        for row in reader:
            total_rows += 1

            for field in TIMING_FIELDS:
                if field not in available_columns:
                    continue

                value = (row.get(field) or "").strip()

                if value:
                    field_stats[field]["populated"] += 1
                else:
                    field_stats[field]["missing"] += 1

            status = "".join(
                (row.get("LoanStatus") or "").upper().split()
            )

            if "LoanStatus" in available_columns:
                status_counts[status or "<BLANK>"] += 1

            approval = parse_date(row.get("ApprovalDate"))
            as_of_date = parse_date(row.get("AsOfDate"))

            disbursement = parse_date(
                row.get("FirstDisbursementDate")
            ) if "FirstDisbursementDate" in available_columns else None

            paid_date = parse_date(
                row.get("PaidInFullDate")
            ) if "PaidInFullDate" in available_columns else None

            chargeoff_date = parse_date(
                row.get("ChargeOffDate")
            ) if "ChargeOffDate" in available_columns else None

            if row.get("ApprovalDate", "").strip() and approval is None:
                chronology["invalid_approval_dates"] += 1

            if "FirstDisbursementDate" in available_columns:
                raw = (row.get("FirstDisbursementDate") or "").strip()

                if raw and disbursement is None:
                    chronology["invalid_disbursement_dates"] += 1

                if approval and disbursement:
                    if disbursement < approval:
                        chronology["disbursement_before_approval"] += 1
                    elif disbursement == approval:
                        chronology["disbursement_same_day_as_approval"] += 1
                    else:
                        chronology["disbursement_after_approval"] += 1

            if "PaidInFullDate" in available_columns:
                raw = (row.get("PaidInFullDate") or "").strip()

                if raw and paid_date is None:
                    chronology["invalid_paid_dates"] += 1

                if approval and paid_date and paid_date < approval:
                    chronology["paid_date_before_approval"] += 1

                if as_of_date and paid_date and paid_date > as_of_date:
                    chronology["paid_date_after_snapshot"] += 1

            if "ChargeOffDate" in available_columns:
                raw = (row.get("ChargeOffDate") or "").strip()

                if raw and chargeoff_date is None:
                    chronology["invalid_chargeoff_dates"] += 1

                if approval and chargeoff_date and chargeoff_date < approval:
                    chronology["chargeoff_date_before_approval"] += 1

                if (
                    as_of_date
                    and chargeoff_date
                    and chargeoff_date > as_of_date
                ):
                    chronology["chargeoff_date_after_snapshot"] += 1

    print(f"Rows analyzed: {total_rows:,}")

    for field, stats in field_stats.items():
        if stats["column_available"]:
            print(
                f"{field}: populated={stats['populated']:,}, "
                f"missing={stats['missing']:,}"
            )
        else:
            print(f"{field}: NOT APPLICABLE (column absent)")

    return {
        "dataset_name": Path(filename).stem,
        "source_file": filename,
        "total_rows": total_rows,
        "field_stats": field_stats,
        "status_counts": status_counts,
        "chronology": chronology,
    }


def write_field_report(results):
    output_file = OUTPUT_DIR / "prediction_timing_field_report.csv"

    rows = []

    for result in results:
        for field, stats in result["field_stats"].items():
            total = result["total_rows"]
            available = stats["column_available"]

            populated = stats["populated"] if available else ""
            missing = stats["missing"] if available else ""

            rows.append({
                "dataset_name": result["dataset_name"],
                "field_name": field,
                "column_available": available,
                "availability_status": stats["availability_status"],
                "total_rows": total,
                "populated_count": populated,
                "missing_count": missing,
                "populated_percentage": (
                    round(stats["populated"] / total * 100, 2)
                    if available and total else ""
                ),
                "missing_percentage": (
                    round(stats["missing"] / total * 100, 2)
                    if available and total else ""
                ),
                "initial_interpretation": FIELD_INTERPRETATIONS[field],
            })

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return output_file


def write_chronology_report(results):
    output_file = (
        OUTPUT_DIR / "prediction_timing_chronology_report.csv"
    )

    rows = []

    for result in results:
        for issue, count in result["chronology"].items():
            rows.append({
                "dataset_name": result["dataset_name"],
                "chronology_check": issue,
                "record_count": count,
            })

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "dataset_name",
                "chronology_check",
                "record_count",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    return output_file


def print_summary(results):
    print("\n========== PREDICTION TIMING SUMMARY ==========")

    for result in results:
        print(f"\n{result['dataset_name']}")

        print("Loan status distribution:")
        for status, count in result["status_counts"].most_common():
            print(f"  {status}: {count:,}")

        print("Chronology findings:")
        if result["chronology"]:
            for issue, count in sorted(result["chronology"].items()):
                print(f"  {issue}: {count:,}")
        else:
            print("  No chronology findings.")

    print("\n===============================================")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = [
        analyze_dataset(filename)
        for filename in DATASET_FILES
    ]

    field_report = write_field_report(results)
    chronology_report = write_chronology_report(results)

    print_summary(results)

    print("\nGenerated reports:")
    print(field_report)
    print(chronology_report)

    print("\nOriginal SBA datasets were not modified.")


if __name__ == "__main__":
    main()

