
"""Independently verify exact duplicate rows in the latest 7(a) dataset."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "01_Original"
    / "credit_risk"
    / "FOIA_7a_FY2020_Present_asof_260930.csv"
)

ENCODING = "utf-8-sig"

def main():
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {SOURCE_FILE}")

    row_hash_counts = Counter()
    total_rows = 0

    print("Starting independent duplicate verification...")
    print(f"Dataset: {SOURCE_FILE.name}")

    with SOURCE_FILE.open(
        "r", encoding=ENCODING, newline=""
    ) as file:
        reader = csv.reader(file)

        headers = next(reader, None)

        if headers is None:
            raise ValueError("CSV file is empty.")

        for row in reader:
            total_rows += 1

            # JSON serialization preserves field boundaries and values.
            serialized_row = json.dumps(
                row,
                ensure_ascii=False,
                separators=(",", ":"),
            )

            row_hash = hashlib.sha256(
                serialized_row.encode("utf-8")
            ).hexdigest()

            row_hash_counts[row_hash] += 1

    duplicate_groups = sum(
        1 for count in row_hash_counts.values() if count > 1
    )

    duplicate_extra_rows = sum(
        count - 1
        for count in row_hash_counts.values()
        if count > 1
    )

    rows_in_duplicate_groups = sum(
        count
        for count in row_hash_counts.values()
        if count > 1
    )

    print("\n========== VERIFICATION RESULTS ==========")
    print(f"Total data rows: {total_rows:,}")
    print(f"Unique complete rows: {len(row_hash_counts):,}")
    print(f"Duplicate groups: {duplicate_groups:,}")
    print(f"Rows belonging to duplicate groups: {rows_in_duplicate_groups:,}")
    print(f"Extra duplicate rows: {duplicate_extra_rows:,}")
    print("==========================================")

    print("\nPrevious results:")
    print("Earlier duplicate inspection: 397")
    print("Quality profiler: 396")

    print("\nVerification completed. Source file was not modified.")

if __name__ == "__main__":
    main()