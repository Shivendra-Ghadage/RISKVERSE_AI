
"""Investigate exact duplicate records across all SBA source datasets."""

import csv
import hashlib
import json
import csv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_DIR = (
    PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "duplicate_investigation_report.csv"
)

DATASET_FILES = [
    "FOIA_504_FY1991_FY2009_asof_260930.csv",
    "FOIA_504_FY2010_Present_asof_260930.csv",
    "FOIA_7a_FY1991_FY1999_asof_260930.csv",
    "FOIA_7a_FY2000_FY2009_asof_260930.csv",
    "FOIA_7a_FY2010_FY2019_asof_260930.csv",
    "FOIA_7a_FY2020_Present_asof_260930.csv",
]

ENCODING = "utf-8-sig"


def investigate_dataset(filename):
    source_path = SOURCE_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(source_path)

    # hash -> [first source row number, occurrence count, duplicate row numbers]
    row_registry = {}
    total_rows = 0

    print(f"\nInvestigating: {filename}")

    with source_path.open(
        "r", encoding=ENCODING, newline=""
    ) as source:
        reader = csv.reader(source)
        headers = next(reader, None)

        if headers is None:
            raise ValueError(f"Empty CSV: {filename}")

        for source_row_number, row in enumerate(reader, start=2):
            total_rows += 1

            serialized = json.dumps(
                row,
                ensure_ascii=False,
                separators=(",", ":"),
            )

            row_hash = hashlib.sha256(
                serialized.encode("utf-8")
            ).hexdigest()

            if row_hash not in row_registry:
                row_registry[row_hash] = [
                    source_row_number,
                    1,
                    [],
                ]
            else:
                row_registry[row_hash][1] += 1
                row_registry[row_hash][2].append(
                    source_row_number
                )

    duplicate_groups = []

    for row_hash, details in row_registry.items():
        first_row, occurrences, repeated_rows = details

        if occurrences > 1:
            duplicate_groups.append({
                "dataset_name": Path(filename).stem,
                "source_file": filename,
                "duplicate_hash": row_hash,
                "first_source_row": first_row,
                "occurrences": occurrences,
                "duplicate_source_rows": ";".join(
                    map(str, repeated_rows)
                ),
                "extra_duplicate_rows": occurrences - 1,
            })

    extra_rows = sum(
        group["extra_duplicate_rows"]
        for group in duplicate_groups
    )

    print(f"Total rows: {total_rows:,}")
    print(f"Duplicate groups: {len(duplicate_groups):,}")
    print(f"Extra duplicate rows: {extra_rows:,}")

    return duplicate_groups


def main():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    all_groups = []

    for filename in DATASET_FILES:
        all_groups.extend(investigate_dataset(filename))

    fieldnames = [
        "dataset_name",
        "source_file",
        "duplicate_hash",
        "first_source_row",
        "occurrences",
        "duplicate_source_rows",
        "extra_duplicate_rows",
    ]

    with OUTPUT_FILE.open(
        "w", encoding="utf-8-sig", newline=""
    ) as output:
        writer = csv.DictWriter(
            output,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(all_groups)

    total_groups = len(all_groups)
    total_extra_rows = sum(
        group["extra_duplicate_rows"]
        for group in all_groups
    )

    print("\n========== FINAL SUMMARY ==========")
    print(f"Duplicate groups: {total_groups:,}")
    print(f"Extra duplicate rows: {total_extra_rows:,}")
    print(f"Report saved: {OUTPUT_FILE}")
    print("Original source datasets were not modified.")
    print("===================================")


if __name__ == "__main__":
    main()
