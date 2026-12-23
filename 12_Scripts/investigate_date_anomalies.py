
"""Investigate date anomalies by dataset, approval year and loan status."""

import csv
from collections import Counter, defaultdict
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

DATE_FIELDS = [
    "ApprovalDate",
    "FirstDisbursementDate",
    "PaidInFullDate",
    "ChargeOffDate",
    "AsOfDate",
]


def parse_date(value):
    value = (value or "").strip()

    if not value:
        return None

    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        return None


def normalize_status(value):
    return "".join((value or "").upper().split())


def analyze_dataset(filename):
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    issue_counts = Counter()
    status_issue_counts = Counter()
    year_issue_counts = Counter()
    field_stats = Counter()

    total_rows = 0

    print(f"\nInvestigating: {filename}")

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"Missing CSV headers: {filename}")

        missing_columns = set(DATE_FIELDS) - set(reader.fieldnames)

        if missing_columns:
            raise ValueError(
                f"Missing required date columns: {sorted(missing_columns)}"
            )

        for source_row_number, row in enumerate(reader, start=2):
            total_rows += 1

            status = normalize_status(row.get("LoanStatus"))
            approval_year = (row.get("ApprovalFY") or "").strip()

            approval = parse_date(row.get("ApprovalDate"))
            disbursement = parse_date(
                row.get("FirstDisbursementDate")
            )
            paid = parse_date(row.get("PaidInFullDate"))
            chargeoff = parse_date(row.get("ChargeOffDate"))
            snapshot = parse_date(row.get("AsOfDate"))

            row_issues = []

            # Invalid date formats
            for field in DATE_FIELDS:
                raw_value = (row.get(field) or "").strip()

                if raw_value and parse_date(raw_value) is None:
                    row_issues.append(
                        (f"INVALID_{field.upper()}_FORMAT", field)
                    )

            # Chronology checks
            if approval and disbursement:
                if disbursement < approval:
                    row_issues.append(
                        ("DISBURSEMENT_BEFORE_APPROVAL",
                         "FirstDisbursementDate")
                    )

            if approval and paid and paid < approval:
                row_issues.append(
                    ("PAID_DATE_BEFORE_APPROVAL", "PaidInFullDate")
                )

            if approval and chargeoff and chargeoff < approval:
                row_issues.append(
                    ("CHARGEOFF_DATE_BEFORE_APPROVAL", "ChargeOffDate")
                )

            if snapshot and paid and paid > snapshot:
                row_issues.append(
                    ("PAID_DATE_AFTER_SNAPSHOT", "PaidInFullDate")
                )

            if snapshot and chargeoff and chargeoff > snapshot:
                row_issues.append(
                    ("CHARGEOFF_DATE_AFTER_SNAPSHOT", "ChargeOffDate")
                )

            # Status-dependent missing date checks
            if status == "CHGOFF" and not row.get(
                "ChargeOffDate", ""
            ).strip():
                row_issues.append(
                    ("CHGOFF_WITHOUT_CHARGEOFF_DATE", "ChargeOffDate")
                )

            if status == "PIF" and not row.get(
                "PaidInFullDate", ""
            ).strip():
                row_issues.append(
                    ("PIF_WITHOUT_PAID_DATE", "PaidInFullDate")
                )

            # Record issue counts
            for issue, field in row_issues:
                issue_counts[issue] += 1
                status_issue_counts[(status, issue)] += 1
                year_issue_counts[(approval_year, issue)] += 1
                field_stats[field] += 1

    print(f"Rows analyzed: {total_rows:,}")

    for issue, count in sorted(issue_counts.items()):
        print(f"{issue}: {count:,}")

    return {
        "dataset_name": Path(filename).stem,
        "source_file": filename,
        "total_rows": total_rows,
        "issue_counts": issue_counts,
        "status_issue_counts": status_issue_counts,
        "year_issue_counts": year_issue_counts,
    }


def write_issue_summary(results):
    output_file = OUTPUT_DIR / "date_anomaly_summary.csv"

    rows = []

    for result in results:
        for issue, count in result["issue_counts"].items():
            rows.append({
                "dataset_name": result["dataset_name"],
                "issue_category": issue,
                "record_count": count,
            })

    fieldnames = [
        "dataset_name",
        "issue_category",
        "record_count",
    ]

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return output_file


def write_status_report(results):
    output_file = OUTPUT_DIR / "date_anomalies_by_status.csv"

    rows = []

    for result in results:
        for (status, issue), count in (
            result["status_issue_counts"].items()
        ):
            rows.append({
                "dataset_name": result["dataset_name"],
                "loan_status": status or "<BLANK>",
                "issue_category": issue,
                "record_count": count,
            })

    fieldnames = [
        "dataset_name",
        "loan_status",
        "issue_category",
        "record_count",
    ]

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return output_file


def write_year_report(results):
    output_file = OUTPUT_DIR / "date_anomalies_by_approval_year.csv"

    rows = []

    for result in results:
        for (year, issue), count in (
            result["year_issue_counts"].items()
        ):
            rows.append({
                "dataset_name": result["dataset_name"],
                "approval_year": year or "<BLANK>",
                "issue_category": issue,
                "record_count": count,
            })

    fieldnames = [
        "dataset_name",
        "approval_year",
        "issue_category",
        "record_count",
    ]

    with output_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return output_file


def print_final_summary(results):
    combined = Counter()

    for result in results:
        combined.update(result["issue_counts"])

    print("\n========== FINAL DATE ANOMALY SUMMARY ==========")

    for issue, count in sorted(combined.items()):
        print(f"{issue}: {count:,}")

    print(f"\nTotal issue occurrences: {sum(combined.values()):,}")
    print("================================================")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = [
        analyze_dataset(filename)
        for filename in DATASET_FILES
    ]

    reports = [
        write_issue_summary(results),
        write_status_report(results),
        write_year_report(results),
    ]

    print_final_summary(results)

    print("\nGenerated reports:")
    for report in reports:
        print(report)

    print("\nOriginal SBA datasets were not modified.")


if __name__ == "__main__":
    main()
