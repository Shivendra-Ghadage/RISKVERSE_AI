
"""Memory-efficient data quality profiler for RISKVERSE AI."""

import csv
import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    METADATA_DIR,
    ORIGINAL_DATA_DIR,
)


logger = logging.getLogger(__name__)

CHUNK_SIZE = 50_000

CATEGORICAL_COLUMNS = {
    "Program",
    "LoanStatus",
    "BusinessType",
    "BusinessAge",
    "ProcessingMethod",
    "FixedorVariableInterestInd",
    "RevolverStatus",
    "CollateralInd",
    "SoldSecMrktInd",
}

NUMERIC_COLUMNS = {
    "GrossApproval",
    "SBAGuaranteedApproval",
    "TermInMonths",
    "InitialInterestRate",
    "ThirdPartyDollars",
    "JobsSupported",
    "GrossChargeOffAmount",
    "NaicsCode",
    "FranchiseCode",
    "CongressionalDistrict",
}

# FranchiseCode is intentionally excluded from numeric checks.
# It contains alphanumeric identifiers such as S-prefixed codes.
NUMERIC_COLUMNS.discard("FranchiseCode")


class QualityProfilerError(Exception):
    """Raised when quality profiling cannot be completed."""


def is_blank(value: str | None) -> bool:
    """Check whether a field is empty or whitespace-only."""
    return value is None or value.strip() == ""


def normalize_row(row: list[str]) -> tuple[str, ...]:
    """Create a consistent representation for exact row comparison."""
    return tuple(row)


def profile_dataset(
    dataset_name: str,
    file_name: str,
) -> dict[str, Any]:
    """Profile missing values, duplicates and value distributions."""

    file_path = ORIGINAL_DATA_DIR / file_name

    if not file_path.is_file():
        raise FileNotFoundError(str(file_path))

    total_rows = 0
    missing_counts = Counter()
    numeric_invalid_counts = Counter()
    categorical_counts = {
        column: Counter()
        for column in CATEGORICAL_COLUMNS
    }

    duplicate_rows = 0
    seen_rows = set()

    headers = None
    numeric_fields_present = set()
    categorical_fields_present = set()

    logger.info("Profiling dataset: %s", dataset_name)

    with file_path.open(
        mode="r",
        encoding=CSV_ENCODING,
        newline="",
    ) as source_file:

        reader = csv.reader(source_file)

        try:
            headers = next(reader)
        except StopIteration as exc:
            raise QualityProfilerError(
                f"Empty dataset: {file_name}"
            ) from exc

        header_index = {
            column: index
            for index, column in enumerate(headers)
        }

        numeric_fields_present = (
            NUMERIC_COLUMNS & set(headers)
        )

        categorical_fields_present = (
            CATEGORICAL_COLUMNS & set(headers)
        )

        for row in reader:
            total_rows += 1

            if len(row) != len(headers):
                continue

            # Exact full-row duplicate detection.
            row_key = normalize_row(row)

            if row_key in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(row_key)

            # Missing values and blank values.
            for column, index in header_index.items():
                value = row[index]

                if is_blank(value):
                    missing_counts[column] += 1

            # Numeric conversion checks.
            for column in numeric_fields_present:
                value = row[header_index[column]].strip()

                if not value:
                    continue

                try:
                    float(value)
                except ValueError:
                    numeric_invalid_counts[column] += 1

            # Categorical value distributions.
            for column in categorical_fields_present:
                value = row[header_index[column]].strip()

                if value:
                    categorical_counts[column][value] += 1
                else:
                    categorical_counts[column]["<BLANK>"] += 1

    missing_summary = {
        column: {
            "missing_count": count,
            "missing_percentage": round(
                (count / total_rows) * 100,
                2,
            ) if total_rows else 0,
        }
        for column, count in sorted(missing_counts.items())
    }

    categorical_summary = {
        column: {
            "distinct_values": len(counts),
            "top_values": dict(counts.most_common(10)),
        }
        for column, counts in categorical_counts.items()
    }

    return {
        "dataset_name": dataset_name,
        "file_name": file_name,
        "total_rows": total_rows,
        "total_columns": len(headers),
        "duplicate_rows": duplicate_rows,
        "missing_values": missing_summary,
        "numeric_invalid_values": dict(
            numeric_invalid_counts
        ),
        "categorical_summary": categorical_summary,
        "status": "SUCCESS",
    }


def save_quality_report(
    results: list[dict[str, Any]],
) -> Path:
    """Save profiling results as a JSON report."""

    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    report_path = (
        METADATA_DIR / "data_quality_profile.json"
    )

    with report_path.open(
        mode="w",
        encoding="utf-8",
    ) as report_file:

        json.dump(
            results,
            report_file,
            indent=4,
            ensure_ascii=False,
        )

    return report_path


def print_quality_report(
    results: list[dict[str, Any]],
) -> None:
    """Print a concise quality profiling summary."""

    print("\n" + "=" * 85)
    print("RISKVERSE AI - DATA QUALITY PROFILE")
    print("=" * 85)

    total_rows = 0

    for result in results:
        print(f"\nDataset: {result['dataset_name']}")
        print(f"Rows: {result['total_rows']:,}")
        print(f"Columns: {result['total_columns']}")
        print(f"Exact duplicate rows: {result['duplicate_rows']:,}")

        missing_total = sum(
            item["missing_count"]
            for item in result["missing_values"].values()
        )

        print(f"Missing cells: {missing_total:,}")

        invalid_values = result["numeric_invalid_values"]

        if invalid_values:
            print("Numeric conversion issues:")

            for column, count in sorted(invalid_values.items()):
                print(f"  {column}: {count:,}")
        else:
            print("Numeric conversion issues: 0")

        total_rows += result["total_rows"]

    print("\n" + "-" * 85)
    print(f"Datasets profiled: {len(results)}")
    print(f"Total rows profiled: {total_rows:,}")
    print("-" * 85)


def run_quality_profiling() -> list[dict[str, Any]]:
    """Profile all six configured datasets."""

    results = []

    for dataset_name, file_name in DATASET_FILES.items():
        try:
            result = profile_dataset(
                dataset_name,
                file_name,
            )
            results.append(result)

        except (OSError, QualityProfilerError) as exc:
            logger.exception(
                "Profiling failed for %s",
                dataset_name,
            )

            results.append({
                "dataset_name": dataset_name,
                "file_name": file_name,
                "status": "FAILED",
                "error": str(exc),
            })

    successful_results = [
        result
        for result in results
        if result["status"] == "SUCCESS"
    ]

    if successful_results:
        report_path = save_quality_report(
            successful_results
        )
        print(f"\nQuality report saved: {report_path}")

    print_quality_report(successful_results)

    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    run_quality_profiling()
