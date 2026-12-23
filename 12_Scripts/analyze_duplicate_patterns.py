
"""Analyze patterns among exact duplicate SBA loan records."""

import csv
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_DIR = (
    PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
)

INPUT_REPORT = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "duplicate_investigation_report.csv"
)

OUTPUT_REPORT = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "duplicate_pattern_analysis.csv"
)

ENCODING = "utf-8-sig"


def clean_value(value):
    """Normalize whitespace for analysis without changing source data."""
    if value is None:
        return ""

    return " ".join(value.split())


def load_duplicate_groups():
    """Load duplicate groups from the investigation report."""
    if not INPUT_REPORT.exists():
        raise FileNotFoundError(INPUT_REPORT)

    groups_by_file = {}

    with INPUT_REPORT.open(
        "r", encoding=ENCODING, newline=""
    ) as file:
        reader = csv.DictReader(file)

        for record in reader:
            filename = record["source_file"]

            first_row = int(record["first_source_row"])

            repeated_rows = [
                int(value)
                for value in record["duplicate_source_rows"].split(";")
                if value.strip()
            ]

            groups_by_file.setdefault(filename, []).append({
                "duplicate_hash": record["duplicate_hash"],
                "first_source_row": first_row,
                "repeated_rows": repeated_rows,
                "occurrences": int(record["occurrences"]),
                "extra_duplicate_rows": int(
                    record["extra_duplicate_rows"]
                ),
            })

    return groups_by_file


def analyze_dataset(filename, groups):
    """Extract representative attributes for each exact duplicate group."""
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    target_rows = {}

    for group_index, group in enumerate(groups):
        target_rows[group["first_source_row"]] = group_index

    records = [None] * len(groups)

    print(f"\nAnalyzing: {filename}")

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as file:
        reader = csv.DictReader(file)

        for source_row_number, row in enumerate(reader, start=2):
            group_index = target_rows.get(source_row_number)

            if group_index is not None:
                records[group_index] = row

            if len(target_rows) == sum(
                record is not None for record in records
            ):
                break

    output_records = []

    for index, group in enumerate(groups):
        row = records[index]

        if row is None:
            raise ValueError(
                f"Could not locate source row "
                f"{group['first_source_row']} in {filename}"
            )

        output_records.append({
            "dataset_name": Path(filename).stem,
            "source_file": filename,
            "duplicate_hash": group["duplicate_hash"],
            "first_source_row": group["first_source_row"],
            "duplicate_source_rows": ";".join(
                map(str, group["repeated_rows"])
            ),
            "occurrences": group["occurrences"],
            "extra_duplicate_rows": group["extra_duplicate_rows"],
            "Program": clean_value(row.get("Program")),
            "ApprovalFY": clean_value(row.get("ApprovalFY")),
            "ApprovalDate": clean_value(row.get("ApprovalDate")),
            "GrossApproval": clean_value(row.get("GrossApproval")),
            "LoanStatus": clean_value(row.get("LoanStatus")),
            "BusinessType": clean_value(row.get("BusinessType")),
            "BusinessAge": clean_value(row.get("BusinessAge")),
            "NaicsCode": clean_value(row.get("NaicsCode")),
            "ProjectState": clean_value(row.get("ProjectState")),
            "LocationID": clean_value(row.get("LocationID")),
            "PaidInFullDate": clean_value(row.get("PaidInFullDate")),
            "ChargeOffDate": clean_value(row.get("ChargeOffDate")),
            "GrossChargeOffAmount": clean_value(
                row.get("GrossChargeOffAmount")
            ),
        })

    print(f"Duplicate groups analyzed: {len(output_records):,}")

    return output_records


def print_summary(records):
    """Print duplicate distribution by dataset and loan status."""
    dataset_counts = Counter()
    status_counts = Counter()
    year_counts = Counter()

    total_extra_rows = 0

    for record in records:
        dataset_counts[record["dataset_name"]] += 1

        status = record["LoanStatus"] or "<BLANK>"
        status_counts[status] += 1

        year = record["ApprovalFY"] or "<BLANK>"
        year_counts[year] += 1

        total_extra_rows += record["extra_duplicate_rows"]

    print("\n========== DUPLICATE PATTERN SUMMARY ==========")

    print("\nDuplicate groups by dataset:")
    for dataset, count in sorted(dataset_counts.items()):
        print(f"{dataset}: {count:,}")

    print("\nDuplicate groups by loan status:")
    for status, count in status_counts.most_common():
        print(f"{status}: {count:,}")

    print("\nTop 15 approval years by duplicate groups:")
    for year, count in year_counts.most_common(15):
        print(f"{year}: {count:,}")

    print(f"\nTotal duplicate groups: {len(records):,}")
    print(f"Total extra duplicate rows: {total_extra_rows:,}")

    print("===============================================")


def main():
    groups_by_file = load_duplicate_groups()

    all_records = []

    for filename, groups in groups_by_file.items():
        records = analyze_dataset(filename, groups)
        all_records.extend(records)

    if not all_records:
        raise ValueError("No duplicate groups were found in the report.")

    fieldnames = list(all_records[0].keys())

    with OUTPUT_REPORT.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(all_records)

    print_summary(all_records)

    print(f"\nDetailed report saved: {OUTPUT_REPORT}")
    print("Original SBA datasets were not modified.")


if __name__ == "__main__":
    main()
