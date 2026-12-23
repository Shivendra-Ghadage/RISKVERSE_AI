
"""Automated data quality rules engine for RISKVERSE AI."""

import csv
import json
import logging
from collections import Counter
from datetime import datetime
from typing import Any

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    METADATA_DIR,
    ORIGINAL_DATA_DIR,
    REQUIRED_COMMON_COLUMNS,
)


logger = logging.getLogger(__name__)

DATE_FORMAT = "%Y-%m-%d"

VALID_STATUSES = {
    "PIF",
    "CHGOFF",
    "CANCLD",
    "EXEMPT",
    "COMMIT",
    "NOTFUNDED",
    "CLOSED",
}

VALID_PROGRAMS = {"7A", "504"}

REQUIRED_ROW_FIELDS = {
    "Program",
    "ApprovalDate",
    "ApprovalFY",
    "GrossApproval",
    "LoanStatus",
}

# Issues in this set make a dataset fail structural validation.
STRUCTURAL_FAILURES = {
    "REQUIRED_VALUE_MISSING",
    "INVALID_PROGRAM",
    "PROGRAM_DATASET_MISMATCH",
    "UNKNOWN_LOAN_STATUS",
    "INVALID_DATE_FORMAT::ApprovalDate",
    "INVALID_DATE_FORMAT::AsOfDate",
}


class QualityRulesError(Exception):
    """Raised when quality validation cannot be completed."""


def normalize_text(value: str | None) -> str:
    """Normalize whitespace and capitalization."""
    return "".join((value or "").split()).upper()


def parse_number(value: str | None) -> float | None:
    """Convert a value to float."""
    value = (value or "").strip()

    if not value:
        return None

    try:
        return float(value)
    except ValueError:
        return None


def parse_date(value: str | None) -> datetime | None:
    """Parse dates in the inspected source format."""
    value = (value or "").strip()

    if not value:
        return None

    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        return None


def add_issue(
    counters: Counter,
    category: str,
    field: str | None = None,
) -> None:
    """Record a quality issue."""
    counters[category] += 1

    if field:
        counters[f"{category}::{field}"] += 1


def validate_dataset(
    dataset_name: str,
    file_name: str,
) -> dict[str, Any]:
    """Run data quality rules against one dataset."""

    file_path = ORIGINAL_DATA_DIR / file_name

    if not file_path.is_file():
        return {
            "dataset_name": dataset_name,
            "status": "FAIL",
            "error": f"Dataset file not found: {file_path}",
        }

    counters = Counter()
    total_rows = 0

    program = (
        "7A" if dataset_name.startswith("7A_") else "504"
    )

    logger.info("Running quality rules: %s", dataset_name)

    with file_path.open(
        mode="r",
        encoding=CSV_ENCODING,
        newline="",
    ) as source_file:

        reader = csv.DictReader(source_file)
        headers = reader.fieldnames or []

        missing_columns = sorted(
            REQUIRED_COMMON_COLUMNS - set(headers)
        )

        if missing_columns:
            return {
                "dataset_name": dataset_name,
                "status": "FAIL",
                "error": "Missing required columns",
                "missing_columns": missing_columns,
            }

        for row in reader:
            total_rows += 1

            # Rule 1: Required fields
            for field in REQUIRED_ROW_FIELDS:
                if not (row.get(field) or "").strip():
                    add_issue(
                        counters,
                        "REQUIRED_VALUE_MISSING",
                        field,
                    )

            # Rule 2: Program validation
            row_program = normalize_text(row.get("Program"))

            if row_program not in VALID_PROGRAMS:
                add_issue(counters, "INVALID_PROGRAM")
            elif row_program != program:
                add_issue(counters, "PROGRAM_DATASET_MISMATCH")

            # Rule 3: Loan status validation
            status = normalize_text(row.get("LoanStatus"))

            if status not in VALID_STATUSES:
                add_issue(counters, "UNKNOWN_LOAN_STATUS")

            # Rule 4: Approval amount validation
            gross = parse_number(row.get("GrossApproval"))

            if gross is not None and gross <= 0:
                add_issue(
                    counters,
                    "NON_POSITIVE_AMOUNT",
                    "GrossApproval",
                )

            if program == "7A":
                guaranteed = parse_number(
                    row.get("SBAGuaranteedApproval")
                )

                if guaranteed is not None and guaranteed <= 0:
                    add_issue(
                        counters,
                        "NON_POSITIVE_AMOUNT",
                        "SBAGuaranteedApproval",
                    )

            # Rule 5: Loan term and interest rate
            term = parse_number(row.get("TermInMonths"))

            if term is not None:
                if term == 0:
                    add_issue(counters, "ZERO_LOAN_TERM")
                elif term < 0:
                    add_issue(counters, "NEGATIVE_LOAN_TERM")
                elif term > 360:
                    add_issue(counters, "TERM_OVER_360_MONTHS")

            rate = parse_number(row.get("InitialInterestRate"))

            if rate is not None:
                if rate == 0:
                    add_issue(counters, "ZERO_INTEREST_RATE")
                elif rate < 0:
                    add_issue(counters, "NEGATIVE_INTEREST_RATE")
                elif rate > 25:
                    add_issue(counters, "INTEREST_RATE_OVER_25")

            # Rule 6: Date validation
            date_fields = {
                "ApprovalDate": row.get("ApprovalDate"),
                "FirstDisbursementDate": row.get(
                    "FirstDisbursementDate"
                ),
                "PaidInFullDate": row.get("PaidInFullDate"),
                "ChargeOffDate": row.get("ChargeOffDate"),
                "AsOfDate": row.get("AsOfDate"),
            }

            parsed_dates = {}

            for field, raw_value in date_fields.items():
                if (raw_value or "").strip():
                    parsed = parse_date(raw_value)
                    parsed_dates[field] = parsed

                    if parsed is None:
                        add_issue(
                            counters,
                            "INVALID_DATE_FORMAT",
                            field,
                        )
                else:
                    parsed_dates[field] = None

            approval = parsed_dates["ApprovalDate"]
            disbursement = parsed_dates["FirstDisbursementDate"]
            paid_date = parsed_dates["PaidInFullDate"]
            chargeoff_date = parsed_dates["ChargeOffDate"]
            snapshot_date = parsed_dates["AsOfDate"]

            if approval and disbursement:
                if disbursement < approval:
                    add_issue(
                        counters,
                        "DISBURSEMENT_BEFORE_APPROVAL",
                    )

            if approval and paid_date:
                if paid_date < approval:
                    add_issue(
                        counters,
                        "PAID_DATE_BEFORE_APPROVAL",
                    )

            if snapshot_date:
                for field in (
                    "FirstDisbursementDate",
                    "PaidInFullDate",
                    "ChargeOffDate",
                ):
                    event_date = parsed_dates[field]

                    if event_date and event_date > snapshot_date:
                        add_issue(
                            counters,
                            "EVENT_DATE_AFTER_SNAPSHOT",
                            field,
                        )

            # Rule 7: Loan status and outcome-date consistency
            if status == "PIF" and paid_date is None:
                add_issue(counters, "PIF_WITHOUT_PAID_DATE")

            if status == "CHGOFF" and chargeoff_date is None:
                add_issue(counters, "CHGOFF_WITHOUT_CHARGEOFF_DATE")

            if status == "PIF" and chargeoff_date is not None:
                add_issue(counters, "PIF_WITH_CHARGEOFF_DATE")

            if status == "CHGOFF" and paid_date is not None:
                add_issue(counters, "CHGOFF_WITH_PAID_DATE")

    # Classify dataset-level validation result.
    structural_issue_count = sum(
        counters[issue]
        for issue in STRUCTURAL_FAILURES
    )

    total_issue_count = sum(
        count
        for issue, count in counters.items()
        if "::" not in issue
    )

    if structural_issue_count > 0:
        result_status = "FAIL"
    elif total_issue_count > 0:
        result_status = "PASS_WITH_WARNINGS"
    else:
        result_status = "PASS"

    return {
        "dataset_name": dataset_name,
        "file_name": file_name,
        "program": program,
        "total_rows": total_rows,
        "status": result_status,
        "total_issue_count": total_issue_count,
        "structural_issue_count": structural_issue_count,
        "issue_counts": dict(sorted(counters.items())),
    }


def run_quality_rules() -> list[dict[str, Any]]:
    """Validate all configured source datasets."""

    results = []

    for dataset_name, file_name in DATASET_FILES.items():
        try:
            result = validate_dataset(
                dataset_name,
                file_name,
            )
        except (OSError, csv.Error, QualityRulesError) as exc:
            logger.exception(
                "Quality validation failed: %s",
                dataset_name,
            )

            result = {
                "dataset_name": dataset_name,
                "status": "FAIL",
                "error": str(exc),
            }

        results.append(result)

    return results


def save_rules_report(
    results: list[dict[str, Any]],
):
    """Save the quality rules report as JSON."""

    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    report_path = METADATA_DIR / "quality_rules_report.json"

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


def print_rules_report(
    results: list[dict[str, Any]],
) -> None:
    """Print quality validation results."""

    print("\n" + "=" * 90)
    print("RISKVERSE AI - AUTOMATED DATA QUALITY RULES REPORT")
    print("=" * 90)

    passed = 0
    warnings = 0
    failed = 0
    total_rows = 0

    for result in results:
        status = result["status"]

        print(f"\nDataset: {result['dataset_name']}")
        print(f"Status : {status}")

        if "total_rows" not in result:
            print(f"Error  : {result.get('error', 'Unknown error')}")
            failed += 1
            continue

        total_rows += result["total_rows"]

        print(f"Rows   : {result['total_rows']:,}")
        print(f"Total issues: {result['total_issue_count']:,}")

        if status == "PASS":
            passed += 1
        elif status == "PASS_WITH_WARNINGS":
            warnings += 1
        else:
            failed += 1

        issues = result["issue_counts"]

        if issues:
            print("Issues:")

            for issue, count in issues.items():
                if "::" not in issue:
                    print(f"  {issue}: {count:,}")
        else:
            print("Issues : None detected")

    print("\n" + "-" * 90)
    print(f"Datasets processed : {len(results)}")
    print(f"Passed             : {passed}")
    print(f"Passed with warnings: {warnings}")
    print(f"Failed             : {failed}")
    print(f"Total rows         : {total_rows:,}")
    print("-" * 90)
    print("Original source files were not modified.")
    print("=" * 90)


def main() -> None:
    """Execute the quality rules workflow."""

    results = run_quality_rules()

    report_path = save_rules_report(results)

    print_rules_report(results)

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    main()
