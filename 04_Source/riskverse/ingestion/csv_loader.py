
"""CSV ingestion engine for RISKVERSE AI.

Loads the six official SBA 7(a) and 504 source datasets.
Original source files are never modified.
"""

import csv
import logging
from pathlib import Path
from typing import Any

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    ORIGINAL_DATA_DIR,
)


logger = logging.getLogger(__name__)


class DataIngestionError(Exception):
    """Raised when a source dataset cannot be ingested."""


def inspect_csv_file(file_path: Path) -> dict[str, Any]:
    """Inspect a CSV file and return its basic metadata."""

    if not file_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with file_path.open(
        mode="r",
        encoding=CSV_ENCODING,
        newline="",
    ) as source_file:

        reader = csv.reader(source_file)

        try:
            headers = next(reader)
        except StopIteration as exc:
            raise DataIngestionError(
                f"CSV file is empty: {file_path.name}"
            ) from exc

        if not headers:
            raise DataIngestionError(
                f"CSV header is empty: {file_path.name}"
            )

        if len(headers) != len(set(headers)):
            raise DataIngestionError(
                f"Duplicate column names found: {file_path.name}"
            )

        row_count = 0
        malformed_rows = 0

        for row in reader:
            row_count += 1

            if len(row) != len(headers):
                malformed_rows += 1

    return {
        "file_name": file_path.name,
        "file_path": str(file_path),
        "row_count": row_count,
        "column_count": len(headers),
        "columns": headers,
        "malformed_rows": malformed_rows,
        "file_size_mb": round(
            file_path.stat().st_size / (1024 * 1024),
            2,
        ),
        "status": "SUCCESS" if malformed_rows == 0 else "WARNING",
    }


def inspect_all_datasets() -> list[dict[str, Any]]:
    """Inspect all configured SBA CSV datasets."""

    results = []

    for dataset_name, file_name in DATASET_FILES.items():
        file_path = ORIGINAL_DATA_DIR / file_name

        logger.info("Inspecting dataset: %s", dataset_name)

        try:
            metadata = inspect_csv_file(file_path)
            metadata["dataset_name"] = dataset_name
            results.append(metadata)

        except (FileNotFoundError, DataIngestionError, OSError) as exc:
            logger.exception(
                "Dataset inspection failed: %s",
                dataset_name,
            )

            results.append({
                "dataset_name": dataset_name,
                "file_name": file_name,
                "status": "FAILED",
                "error": str(exc),
            })

    return results


def print_ingestion_report(
    results: list[dict[str, Any]],
) -> None:
    """Print a readable ingestion summary."""

    print("\n" + "=" * 85)
    print("RISKVERSE AI - DATA INGESTION REPORT")
    print("=" * 85)

    total_rows = 0
    successful = 0
    failed = 0
    warning = 0

    for result in results:
        status = result["status"]

        print(f"\nDataset : {result['dataset_name']}")
        print(f"File    : {result['file_name']}")
        print(f"Status  : {status}")

        if status in {"SUCCESS", "WARNING"}:
            print(f"Rows    : {result['row_count']:,}")
            print(f"Columns : {result['column_count']}")
            print(f"Size    : {result['file_size_mb']} MB")
            print(f"Malformed rows: {result['malformed_rows']:,}")

            total_rows += result["row_count"]

            if status == "SUCCESS":
                successful += 1
            else:
                warning += 1
        else:
            print(f"Error   : {result['error']}")
            failed += 1

    print("\n" + "-" * 85)
    print(f"Total datasets : {len(results)}")
    print(f"Successful     : {successful}")
    print(f"Warnings       : {warning}")
    print(f"Failed         : {failed}")
    print(f"Total rows     : {total_rows:,}")
    print("-" * 85)

    if failed == 0 and warning == 0:
        print("INGESTION STATUS: ALL DATASETS PASSED")
    elif failed == 0:
        print("INGESTION STATUS: COMPLETED WITH WARNINGS")
    else:
        print("INGESTION STATUS: COMPLETED WITH FAILURES")

    print("=" * 85)


def run_ingestion() -> list[dict[str, Any]]:
    """Run the complete source dataset inspection."""

    if not ORIGINAL_DATA_DIR.is_dir():
        raise DataIngestionError(
            f"Source directory does not exist: {ORIGINAL_DATA_DIR}"
        )

    results = inspect_all_datasets()

    print_ingestion_report(results)

    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    run_ingestion()
