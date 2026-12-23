
"""Schema validation engine for RISKVERSE AI."""

import csv
import logging
from pathlib import Path
from typing import Any

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    ORIGINAL_DATA_DIR,
    REQUIRED_COMMON_COLUMNS,
)


logger = logging.getLogger(__name__)


# Program-specific columns based on the inspected SBA schemas.
PROGRAM_SPECIFIC_COLUMNS = {
    "7A": {
        "BankName",
        "BankFDICNumber",
        "BankNCUANumber",
        "SBAGuaranteedApproval",
        "InitialInterestRate",
        "FixedorVariableInterestInd",
        "RevolverStatus",
        "SoldSecMrktInd",
    },
    "504": {
        "CDC_Name",
        "ThirdPartyLender_Name",
        "ThirdPartyDollars",
    },
}


class SchemaValidationError(Exception):
    """Raised when a dataset schema cannot be validated."""


def read_csv_headers(file_path: Path) -> list[str]:
    """Read CSV headers without loading the complete dataset."""

    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    with file_path.open(
        mode="r",
        encoding=CSV_ENCODING,
        newline="",
    ) as file:
        reader = csv.reader(file)

        try:
            headers = next(reader)
        except StopIteration as exc:
            raise SchemaValidationError(
                f"Empty CSV file: {file_path.name}"
            ) from exc

    if not headers:
        raise SchemaValidationError(
            f"Missing CSV headers: {file_path.name}"
        )

    return headers


def detect_program(dataset_name: str) -> str:
    """Identify the SBA program from the configured dataset name."""

    if dataset_name.startswith("7A_"):
        return "7A"

    if dataset_name.startswith("504_"):
        return "504"

    raise SchemaValidationError(
        f"Unknown dataset program: {dataset_name}"
    )


def validate_dataset_schema(
    dataset_name: str,
    file_name: str,
) -> dict[str, Any]:
    """Validate the schema of one configured dataset."""

    file_path = ORIGINAL_DATA_DIR / file_name

    result = {
        "dataset_name": dataset_name,
        "file_name": file_name,
        "status": "FAILED",
        "errors": [],
        "warnings": [],
        "column_count": 0,
        "program": None,
    }

    try:
        headers = read_csv_headers(file_path)
        result["column_count"] = len(headers)

        program = detect_program(dataset_name)
        result["program"] = program

        header_set = set(headers)

        # Check duplicate column names.
        duplicate_columns = sorted({
            column
            for column in headers
            if headers.count(column) > 1
        })

        if duplicate_columns:
            result["errors"].append(
                f"Duplicate columns: {duplicate_columns}"
            )

        # Check common required fields.
        missing_common = sorted(
            REQUIRED_COMMON_COLUMNS - header_set
        )

        if missing_common:
            result["errors"].append(
                f"Missing common columns: {missing_common}"
            )

        # Check program-specific required fields.
        expected_specific = PROGRAM_SPECIFIC_COLUMNS[program]

        missing_specific = sorted(
            expected_specific - header_set
        )

        if missing_specific:
            result["errors"].append(
                f"Missing {program} columns: {missing_specific}"
            )

        # Informational check for unexpected program-specific fields.
        other_program = "504" if program == "7A" else "7A"

        unexpected_specific = sorted(
            header_set & PROGRAM_SPECIFIC_COLUMNS[other_program]
        )

        if unexpected_specific:
            result["warnings"].append(
                f"Columns associated with {other_program} "
                f"schema detected: {unexpected_specific}"
            )

        result["status"] = (
            "PASSED" if not result["errors"] else "FAILED"
        )

    except (OSError, SchemaValidationError) as exc:
        result["errors"].append(str(exc))

    return result


def validate_all_schemas() -> list[dict[str, Any]]:
    """Validate all configured SBA dataset schemas."""

    results = []

    for dataset_name, file_name in DATASET_FILES.items():
        logger.info("Validating schema: %s", dataset_name)

        result = validate_dataset_schema(
            dataset_name=dataset_name,
            file_name=file_name,
        )

        results.append(result)

    return results


def print_schema_report(
    results: list[dict[str, Any]],
) -> None:
    """Print the schema validation report."""

    print("\n" + "=" * 85)
    print("RISKVERSE AI - SCHEMA VALIDATION REPORT")
    print("=" * 85)

    passed = 0
    failed = 0
    warning_count = 0

    for result in results:
        print(f"\nDataset : {result['dataset_name']}")
        print(f"Program : {result['program']}")
        print(f"Columns : {result['column_count']}")
        print(f"Status  : {result['status']}")

        if result["status"] == "PASSED":
            passed += 1
        else:
            failed += 1

        for error in result["errors"]:
            print(f"ERROR   : {error}")

        for warning in result["warnings"]:
            print(f"WARNING : {warning}")
            warning_count += 1

    print("\n" + "-" * 85)
    print(f"Total datasets : {len(results)}")
    print(f"Passed         : {passed}")
    print(f"Failed         : {failed}")
    print(f"Warnings       : {warning_count}")
    print("-" * 85)

    if failed == 0:
        print("SCHEMA VALIDATION: ALL DATASETS PASSED")
    else:
        print("SCHEMA VALIDATION: FAILURES DETECTED")

    print("=" * 85)


def run_schema_validation() -> list[dict[str, Any]]:
    """Run schema validation for all source datasets."""

    results = validate_all_schemas()
    print_schema_report(results)

    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    run_schema_validation()
