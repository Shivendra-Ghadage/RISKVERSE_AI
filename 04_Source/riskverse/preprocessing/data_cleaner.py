
"""Memory-efficient preprocessing engine for RISKVERSE AI.

Preserves original SBA values and adds standardized analytical fields.
Identifies exact duplicate source records without deleting any rows.
Original source files are never modified.
"""

import csv
import hashlib
import json
import logging
import sqlite3
import tempfile

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    INTERIM_DATA_DIR,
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
    "CongressionalDistrict",
}

DATE_COLUMNS = {
    "AsOfDate",
    "ApprovalDate",
    "FirstDisbursementDate",
    "PaidInFullDate",
    "ChargeOffDate",
}

VALID_PROGRAMS = {"7A", "504"}


class DataCleaningError(Exception):
    """Raised when preprocessing cannot be completed."""


def normalize_text(value: str | None) -> str:
    """Remove whitespace and standardize text capitalization."""

    if value is None:
        return ""

    return "".join(value.split()).upper()


def validate_numeric(value: str | None) -> str | None:
    """Validate numeric text without changing original source values."""

    if value is None or value.strip() == "":
        return None

    try:
        number = Decimal(value.strip())

        if not number.is_finite():
            return None

        return str(number)

    except (InvalidOperation, ValueError):
        return None


def validate_date(value: str | None) -> str | None:
    """Validate the inspected source date format YYYY-MM-DD."""

    if value is None or value.strip() == "":
        return None

    from datetime import datetime

    try:
        parsed_date = datetime.strptime(
            value.strip(),
            "%Y-%m-%d",
        )
        return parsed_date.strftime("%Y-%m-%d")

    except ValueError:
        return None


def detect_program(dataset_name: str) -> str:
    """Determine the expected program from the dataset identifier."""

    if dataset_name.startswith("7A_"):
        return "7A"

    if dataset_name.startswith("504_"):
        return "504"

    raise DataCleaningError(
        f"Cannot identify SBA program for dataset: {dataset_name}"
    )


def prepare_output_headers(
    source_headers: list[str],
) -> list[str]:
    """Create output schema while preserving original columns."""

    reserved_columns = {
        "source_dataset",
        "source_file",
        "source_row_number",
        "program_from_dataset",
        "quality_flags",
        "is_exact_duplicate",
        "duplicate_group_id",
        "duplicate_occurrence_number",
        "duplicate_group_size",
    }

    collisions = reserved_columns.intersection(source_headers)

    if collisions:
        raise DataCleaningError(
            f"Source contains reserved metadata columns: "
            f"{sorted(collisions)}"
        )

    output_headers = list(source_headers)

    for column in source_headers:

        if column in CATEGORICAL_COLUMNS:
            output_headers.append(f"{column}_normalized")

        elif column in NUMERIC_COLUMNS:
            output_headers.append(f"{column}_parsed")

        elif column in DATE_COLUMNS:
            output_headers.append(f"{column}_parsed")

    output_headers.extend([
        "source_dataset",
        "source_file",
        "source_row_number",
        "program_from_dataset",
        "quality_flags",
        "is_exact_duplicate",
        "duplicate_group_id",
        "duplicate_occurrence_number",
        "duplicate_group_size",
    ])

    return output_headers


def calculate_row_hash(
    row: dict[str, str],
    source_headers: list[str],
) -> str:
    """Create a stable hash from original source values only."""

    original_values = [
        row.get(column, "")
        for column in source_headers
    ]

    serialized = json.dumps(
        original_values,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def build_duplicate_index(
    source_path: Path,
    source_headers: list[str],
    database_path: Path,
    max_rows: int | None = None,
) -> dict[str, int]:
    """Build a disk-backed index of exact duplicate source records.

    If max_rows is provided, only that many source records are indexed.
    This ensures sample-mode duplicate detection is sample-specific.
    """

    connection = sqlite3.connect(database_path)

    try:

        connection.execute("""
            CREATE TABLE duplicate_index (
                row_hash TEXT PRIMARY KEY,
                occurrence_count INTEGER NOT NULL
            )
        """)

        total_rows = 0

        with source_path.open(
            mode="r",
            encoding=CSV_ENCODING,
            newline="",
        ) as source_file:

            reader = csv.DictReader(source_file)

            for row in reader:

                if None in row:
                    raise DataCleaningError(
                        f"Malformed source row in {source_path.name}. "
                        f"Source row: {total_rows + 2}"
                    )

                total_rows += 1

                row_hash = calculate_row_hash(
                    row,
                    source_headers,
                )

                connection.execute("""
                    INSERT INTO duplicate_index (
                        row_hash,
                        occurrence_count
                    )
                    VALUES (?, 1)
                    ON CONFLICT(row_hash)
                    DO UPDATE SET
                        occurrence_count =
                        occurrence_count + 1
                """, (row_hash,))

                if total_rows % CHUNK_SIZE == 0:
                    connection.commit()

                    logger.info(
                        "Duplicate scan: %s rows checked",
                        total_rows,
                    )

                if (
                    max_rows is not None
                    and total_rows >= max_rows
                ):
                    break

        connection.commit()

        duplicate_lookup = {
            row_hash: count
            for row_hash, count in connection.execute("""
                SELECT row_hash, occurrence_count
                FROM duplicate_index
                WHERE occurrence_count > 1
            """)
        }

        duplicate_extra_rows = sum(
            count - 1
            for count in duplicate_lookup.values()
        )

        duplicate_member_rows = sum(
            count
            for count in duplicate_lookup.values()
        )

        logger.info(
            "Duplicate scan completed: %s rows, "
            "%s duplicate groups, %s duplicate member rows, "
            "%s extra duplicate rows",
            total_rows,
            len(duplicate_lookup),
            duplicate_member_rows,
            duplicate_extra_rows,
        )

        return duplicate_lookup

    finally:
        connection.close()


def preprocess_row(
    row: dict[str, str],
    source_headers: list[str],
    dataset_name: str,
    source_file: str,
    source_row_number: int,
    expected_program: str,
    duplicate_group_size: int = 1,
    duplicate_occurrence_number: int = 0,
) -> dict[str, Any]:
    """Transform one row without overwriting original values."""

    output_row = dict(row)
    quality_flags = []

    for column in source_headers:

        original_value = row.get(column, "")

        if column in CATEGORICAL_COLUMNS:

            normalized_value = normalize_text(original_value)

            output_row[f"{column}_normalized"] = normalized_value

            if column == "Program":

                if normalized_value not in VALID_PROGRAMS:
                    quality_flags.append("INVALID_PROGRAM")

                elif normalized_value != expected_program:
                    quality_flags.append(
                        "PROGRAM_DATASET_MISMATCH"
                    )

        elif column in NUMERIC_COLUMNS:

            parsed_value = validate_numeric(original_value)

            output_row[f"{column}_parsed"] = (
                parsed_value if parsed_value is not None else ""
            )

            if original_value and original_value.strip():
                if parsed_value is None:
                    quality_flags.append(
                        f"INVALID_NUMERIC_VALUE::{column}"
                    )

        elif column in DATE_COLUMNS:

            parsed_value = validate_date(original_value)

            output_row[f"{column}_parsed"] = (
                parsed_value if parsed_value is not None else ""
            )

            if original_value and original_value.strip():
                if parsed_value is None:
                    quality_flags.append(
                        f"INVALID_DATE_FORMAT::{column}"
                    )

    required_fields = {
        "Program",
        "ApprovalDate",
        "ApprovalFY",
        "GrossApproval",
        "LoanStatus",
    }

    for field in required_fields:

        if field in source_headers:
            if not (row.get(field) or "").strip():
                quality_flags.append(
                    f"REQUIRED_VALUE_MISSING::{field}"
                )

    is_duplicate = duplicate_group_size > 1

    duplicate_group_id = (
        f"DUP_{calculate_row_hash(row, source_headers)}"
        if is_duplicate
        else ""
    )

    if is_duplicate:
        quality_flags.append("EXACT_DUPLICATE_RECORD")

    output_row["source_dataset"] = dataset_name
    output_row["source_file"] = source_file
    output_row["source_row_number"] = source_row_number
    output_row["program_from_dataset"] = expected_program

    output_row["quality_flags"] = "|".join(
        sorted(set(quality_flags))
    )

    output_row["is_exact_duplicate"] = (
        "True" if is_duplicate else "False"
    )

    output_row["duplicate_group_id"] = duplicate_group_id

    output_row["duplicate_occurrence_number"] = (
        duplicate_occurrence_number if is_duplicate else ""
    )

    output_row["duplicate_group_size"] = (
        duplicate_group_size if is_duplicate else ""
    )

    return output_row


def preprocess_dataset(
    dataset_name: str,
    file_name: str,
    max_rows: int | None = None,
) -> dict[str, Any]:
    """Preprocess one SBA source dataset.

    Sample mode:
        Duplicate detection and output are limited to max_rows.

    Full mode:
        Duplicate detection and output cover the complete source.
    """

    source_path = ORIGINAL_DATA_DIR / file_name

    if not source_path.is_file():
        raise FileNotFoundError(
            f"Source dataset not found: {source_path}"
        )

    if max_rows is not None and max_rows <= 0:
        raise ValueError(
            "max_rows must be a positive integer or None."
        )

    expected_program = detect_program(dataset_name)

    INTERIM_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_suffix = "_sample" if max_rows is not None else ""

    output_file_name = (
        f"interim_{dataset_name}{output_suffix}.csv"
    )

    output_path = INTERIM_DATA_DIR / output_file_name

    total_rows = 0
    flagged_rows = 0
    total_flags = 0
    duplicate_member_rows = 0
    duplicate_extra_rows = 0

    logger.info(
        "Starting preprocessing: %s",
        dataset_name,
    )

    try:

        # Read and validate source headers.
        with source_path.open(
            mode="r",
            encoding=CSV_ENCODING,
            newline="",
        ) as source_file:

            reader = csv.DictReader(source_file)
            source_headers = reader.fieldnames

            if not source_headers:
                raise DataCleaningError(
                    f"Source CSV has no headers: {file_name}"
                )

            if len(source_headers) != len(set(source_headers)):
                raise DataCleaningError(
                    f"Duplicate source headers found: {file_name}"
                )

        # Temporary SQLite index is automatically removed after processing.
        with tempfile.TemporaryDirectory(
            prefix="riskverse_duplicates_"
        ) as temp_directory:

            database_path = (
                Path(temp_directory) / "duplicate_index.sqlite"
            )

            # Pass 1: index only the records that will be processed.
            duplicate_lookup = build_duplicate_index(
                source_path=source_path,
                source_headers=source_headers,
                database_path=database_path,
                max_rows=max_rows,
            )

            duplicate_groups = len(duplicate_lookup)

            duplicate_member_rows = sum(
                duplicate_lookup.values()
            )

            duplicate_extra_rows = sum(
                count - 1
                for count in duplicate_lookup.values()
            )

            # Track occurrence number for each duplicate group.
            duplicate_occurrences: dict[str, int] = {}

            # Pass 2: process the same record range and write output.
            with source_path.open(
                mode="r",
                encoding=CSV_ENCODING,
                newline="",
            ) as source_file:

                reader = csv.DictReader(source_file)

                output_headers = prepare_output_headers(
                    source_headers
                )

                with output_path.open(
                    mode="w",
                    encoding="utf-8-sig",
                    newline="",
                ) as destination_file:

                    writer = csv.DictWriter(
                        destination_file,
                        fieldnames=output_headers,
                        extrasaction="raise",
                    )

                    writer.writeheader()

                    for row in reader:

                        if None in row:
                            raise DataCleaningError(
                                f"Malformed source row in {file_name}. "
                                f"Source row: {total_rows + 2}"
                            )

                        total_rows += 1

                        row_hash = calculate_row_hash(
                            row,
                            source_headers,
                        )

                        group_size = duplicate_lookup.get(
                            row_hash,
                            1,
                        )

                        if group_size > 1:

                            duplicate_occurrences[row_hash] = (
                                duplicate_occurrences.get(
                                    row_hash,
                                    0,
                                ) + 1
                            )

                            occurrence_number = (
                                duplicate_occurrences[row_hash]
                            )

                        else:
                            occurrence_number = 0

                        processed_row = preprocess_row(
                            row=row,
                            source_headers=source_headers,
                            dataset_name=dataset_name,
                            source_file=file_name,
                            source_row_number=total_rows + 1,
                            expected_program=expected_program,
                            duplicate_group_size=group_size,
                            duplicate_occurrence_number=(
                                occurrence_number
                            ),
                        )

                        flags = processed_row["quality_flags"]

                        if flags:
                            flagged_rows += 1
                            total_flags += len(flags.split("|"))

                        writer.writerow(processed_row)

                        if total_rows % CHUNK_SIZE == 0:
                            logger.info(
                                "%s: processed %s rows",
                                dataset_name,
                                total_rows,
                            )

                        if (
                            max_rows is not None
                            and total_rows >= max_rows
                        ):
                            break

    except (
        OSError,
        csv.Error,
        sqlite3.Error,
    ) as exc:

        raise DataCleaningError(
            f"Preprocessing failed for {dataset_name}: {exc}"
        ) from exc

    result = {
        "dataset_name": dataset_name,
        "source_file": file_name,
        "output_file": output_file_name,
        "program": expected_program,
        "processed_rows": total_rows,
        "flagged_rows": flagged_rows,
        "total_quality_flags": total_flags,
        "duplicate_groups": duplicate_groups,
        "duplicate_member_rows": duplicate_member_rows,
        "duplicate_extra_rows": duplicate_extra_rows,
        "status": "SUCCESS",
        "sample_mode": max_rows is not None,
    }

    logger.info(
        "Completed %s: %s rows processed, "
        "%s duplicate groups identified",
        dataset_name,
        total_rows,
        duplicate_groups,
    )

    return result


def run_preprocessing(
    max_rows: int | None = None,
) -> list[dict[str, Any]]:
    """Run preprocessing for all six configured datasets."""

    results = []

    print("\n" + "=" * 75)
    print("RISKVERSE AI - DATA PREPROCESSING ENGINE")
    print("=" * 75)

    for dataset_name, file_name in DATASET_FILES.items():

        print(f"\nProcessing: {dataset_name}")

        try:

            result = preprocess_dataset(
                dataset_name=dataset_name,
                file_name=file_name,
                max_rows=max_rows,
            )

            results.append(result)

            print(f"Status                  : {result['status']}")
            print(f"Rows processed          : {result['processed_rows']:,}")
            print(f"Flagged rows            : {result['flagged_rows']:,}")
            print(f"Quality flags           : {result['total_quality_flags']:,}")
            print(f"Duplicate groups        : {result['duplicate_groups']:,}")
            print(
                "Duplicate member rows  : "
                f"{result['duplicate_member_rows']:,}"
            )
            print(
                "Extra duplicate rows   : "
                f"{result['duplicate_extra_rows']:,}"
            )
            print(f"Output                  : {result['output_file']}")

        except (
            DataCleaningError,
            FileNotFoundError,
            OSError,
            ValueError,
        ) as exc:

            logger.exception(
                "Preprocessing failed: %s",
                dataset_name,
            )

            results.append({
                "dataset_name": dataset_name,
                "status": "FAILED",
                "error": str(exc),
            })

            print(f"FAILED: {exc}")

    successful = sum(
        result["status"] == "SUCCESS"
        for result in results
    )

    failed = len(results) - successful

    print("\n" + "=" * 75)
    print("PREPROCESSING SUMMARY")
    print("=" * 75)
    print(f"Total datasets : {len(results)}")
    print(f"Successful     : {successful}")
    print(f"Failed         : {failed}")
    print(f"Output folder  : {INTERIM_DATA_DIR}")
    print("=" * 75)

    return results


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    # Initial sample run: 1,000 records from each source dataset.
    run_preprocessing(max_rows=1_000)
