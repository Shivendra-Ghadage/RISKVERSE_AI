
"""Detailed data quality issue reporter for RISKVERSE AI."""

import csv
import logging
from collections import Counter
from datetime import datetime

from riskverse.config.settings import (
    CSV_ENCODING,
    DATASET_FILES,
    METADATA_DIR,
    ORIGINAL_DATA_DIR,
)


logger = logging.getLogger(__name__)

DATE_FORMAT = "%Y-%m-%d"

VALID_PROGRAMS = {"7A", "504"}

VALID_STATUSES = {
    "PIF",
    "CHGOFF",
    "CANCLD",
    "EXEMPT",
    "COMMIT",
    "NOTFUNDED",
    "CLOSED",
}


def normalize_text(value):
    """Normalize text for validation."""
    return "".join((value or "").split()).upper()


def parse_number(value):
    """Convert a value to float."""
    value = (value or "").strip()

    if not value:
        return None

    try:
        return float(value)
    except ValueError:
        return None


def parse_date(value):
    """Parse a date using the source date format."""
    value = (value or "").strip()

    if not value:
        return None

    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        return None


class IssueReporter:
    """Generate record-level quality issue reports."""

    REPORT_COLUMNS = [
        "dataset_name",
        "source_file",
        "source_row_number",
        "issue_category",
        "column_name",
        "original_value",
        "related_value",
        "severity",
        "description",
    ]

    def __init__(self):
        self.issue_counts = Counter()
        self.total_issues = 0

    def record_issue(
        self,
        writer,
        dataset_name,
        file_name,
        row_number,
        category,
        column_name,
        original_value,
        related_value="",
        severity="WARNING",
        description="",
    ):
        """Write one issue occurrence to the report."""

        writer.writerow({
            "dataset_name": dataset_name,
            "source_file": file_name,
            "source_row_number": row_number,
            "issue_category": category,
            "column_name": column_name,
            "original_value": original_value or "",
            "related_value": related_value or "",
            "severity": severity,
            "description": description,
        })

        self.issue_counts[category] += 1
        self.total_issues += 1

    def validate_row(
        self,
        writer,
        dataset_name,
        file_name,
        row_number,
        row,
        program,
    ):
        """Inspect one record and report its quality issues."""

        # Rule 1: Required fields
        required_fields = {
            "Program",
            "ApprovalDate",
            "ApprovalFY",
            "GrossApproval",
            "LoanStatus",
        }

        for field in required_fields:
            value = row.get(field, "")

            if not value.strip():
                self.record_issue(
                    writer, dataset_name, file_name, row_number,
                    "REQUIRED_VALUE_MISSING", field, value,
                    severity="FAIL",
                    description="Required field is blank.",
                )

        # Rule 2: Program validation
        row_program = normalize_text(row.get("Program"))

        if row_program not in VALID_PROGRAMS:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "INVALID_PROGRAM", "Program", row.get("Program"),
                severity="FAIL",
                description="Program value is not recognized.",
            )

        elif row_program != program:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "PROGRAM_DATASET_MISMATCH", "Program",
                row.get("Program"),
                related_value=program,
                severity="FAIL",
                description="Program does not match source dataset.",
            )

        # Rule 3: Loan status
        status = normalize_text(row.get("LoanStatus"))

        if status not in VALID_STATUSES:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "UNKNOWN_LOAN_STATUS", "LoanStatus",
                row.get("LoanStatus"),
                severity="FAIL",
                description="Loan status is not recognized.",
            )

        # Rule 4: Approval amount
        gross_raw = row.get("GrossApproval", "")
        gross = parse_number(gross_raw)

        if gross is not None and gross <= 0:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "NON_POSITIVE_AMOUNT", "GrossApproval",
                gross_raw,
                severity="WARNING",
                description="Gross approval is zero or negative.",
            )

        if program == "7A":
            guaranteed_raw = row.get(
                "SBAGuaranteedApproval", ""
            )
            guaranteed = parse_number(guaranteed_raw)

            if guaranteed is not None and guaranteed <= 0:
                self.record_issue(
                    writer, dataset_name, file_name, row_number,
                    "NON_POSITIVE_AMOUNT",
                    "SBAGuaranteedApproval",
                    guaranteed_raw,
                    severity="WARNING",
                    description="Guaranteed approval is zero or negative.",
                )

        # Rule 5: Loan term
        term_raw = row.get("TermInMonths", "")
        term = parse_number(term_raw)

        if term is not None:
            if term == 0:
                category = "ZERO_LOAN_TERM"
                description = "Loan term is zero."
            elif term < 0:
                category = "NEGATIVE_LOAN_TERM"
                description = "Loan term is negative."
            elif term > 360:
                category = "TERM_OVER_360_MONTHS"
                description = "Loan term exceeds 360 months."
            else:
                category = None
                description = ""

            if category:
                self.record_issue(
                    writer, dataset_name, file_name, row_number,
                    category, "TermInMonths", term_raw,
                    severity="WARNING",
                    description=description,
                )

        # Rule 6: Interest rate
        rate_raw = row.get("InitialInterestRate", "")
        rate = parse_number(rate_raw)

        if rate is not None:
            if rate == 0:
                category = "ZERO_INTEREST_RATE"
                description = "Interest rate is zero."
            elif rate < 0:
                category = "NEGATIVE_INTEREST_RATE"
                description = "Interest rate is negative."
            elif rate > 25:
                category = "INTEREST_RATE_OVER_25"
                description = "Interest rate exceeds 25 percent."
            else:
                category = None
                description = ""

            if category:
                self.record_issue(
                    writer, dataset_name, file_name, row_number,
                    category, "InitialInterestRate", rate_raw,
                    severity="WARNING",
                    description=description,
                )

        # Rule 7: Date format validation
        date_fields = [
            "ApprovalDate",
            "FirstDisbursementDate",
            "PaidInFullDate",
            "ChargeOffDate",
            "AsOfDate",
        ]

        dates = {}

        for field in date_fields:
            raw_value = row.get(field, "")

            if raw_value.strip():
                parsed = parse_date(raw_value)
                dates[field] = parsed

                if parsed is None:
                    severity = (
                        "FAIL"
                        if field in {"ApprovalDate", "AsOfDate"}
                        else "WARNING"
                    )

                    self.record_issue(
                        writer, dataset_name, file_name, row_number,
                        "INVALID_DATE_FORMAT", field, raw_value,
                        severity=severity,
                        description="Date does not match YYYY-MM-DD.",
                    )
            else:
                dates[field] = None

        approval = dates["ApprovalDate"]
        disbursement = dates["FirstDisbursementDate"]
        paid_date = dates["PaidInFullDate"]
        chargeoff_date = dates["ChargeOffDate"]
        snapshot = dates["AsOfDate"]

        # Rule 8: Date chronology
        if approval and disbursement and disbursement < approval:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "DISBURSEMENT_BEFORE_APPROVAL",
                "FirstDisbursementDate",
                row.get("FirstDisbursementDate"),
                related_value=row.get("ApprovalDate"),
                description="Disbursement date precedes approval date.",
            )

        if approval and paid_date and paid_date < approval:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "PAID_DATE_BEFORE_APPROVAL",
                "PaidInFullDate",
                row.get("PaidInFullDate"),
                related_value=row.get("ApprovalDate"),
                description="Paid-in-full date precedes approval date.",
            )

        # Rule 9: Dates after snapshot
        if snapshot:
            for field in (
                "FirstDisbursementDate",
                "PaidInFullDate",
                "ChargeOffDate",
            ):
                event_date = dates[field]

                if event_date and event_date > snapshot:
                    self.record_issue(
                        writer, dataset_name, file_name, row_number,
                        "EVENT_DATE_AFTER_SNAPSHOT",
                        field,
                        row.get(field),
                        related_value=row.get("AsOfDate"),
                        description="Event date is after snapshot date.",
                    )

        # Rule 10: Status and outcome-date consistency
        if status == "PIF" and paid_date is None:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "PIF_WITHOUT_PAID_DATE",
                "PaidInFullDate",
                row.get("PaidInFullDate"),
                severity="WARNING",
                description="PIF record has no paid-in-full date.",
            )

        if status == "CHGOFF" and chargeoff_date is None:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "CHGOFF_WITHOUT_CHARGEOFF_DATE",
                "ChargeOffDate",
                row.get("ChargeOffDate"),
                severity="WARNING",
                description="Charged-off record has no charge-off date.",
            )

        if status == "PIF" and chargeoff_date is not None:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "PIF_WITH_CHARGEOFF_DATE",
                "ChargeOffDate",
                row.get("ChargeOffDate"),
                severity="WARNING",
                description="PIF record also has a charge-off date.",
            )

        if status == "CHGOFF" and paid_date is not None:
            self.record_issue(
                writer, dataset_name, file_name, row_number,
                "CHGOFF_WITH_PAID_DATE",
                "PaidInFullDate",
                row.get("PaidInFullDate"),
                severity="WARNING",
                description="Charged-off record also has a paid date.",
            )

    def process_dataset(
        self,
        dataset_name,
        file_name,
        writer,
    ):
        """Process one source CSV."""

        file_path = ORIGINAL_DATA_DIR / file_name

        if not file_path.is_file():
            raise FileNotFoundError(str(file_path))

        program = (
            "7A" if dataset_name.startswith("7A_") else "504"
        )

        rows_processed = 0

        with file_path.open(
            mode="r",
            encoding=CSV_ENCODING,
            newline="",
        ) as source_file:

            reader = csv.DictReader(source_file)

            for row_number, row in enumerate(reader, start=2):
                rows_processed += 1

                self.validate_row(
                    writer=writer,
                    dataset_name=dataset_name,
                    file_name=file_name,
                    row_number=row_number,
                    row=row,
                    program=program,
                )

        return rows_processed

    def run(self):
        """Generate the complete detailed issue report."""

        METADATA_DIR.mkdir(parents=True, exist_ok=True)

        report_path = (
            METADATA_DIR / "detailed_quality_issues.csv"
        )

        dataset_results = []

        with report_path.open(
            mode="w",
            encoding="utf-8-sig",
            newline="",
        ) as report_file:

            writer = csv.DictWriter(
                report_file,
                fieldnames=self.REPORT_COLUMNS,
            )

            writer.writeheader()

            for dataset_name, file_name in DATASET_FILES.items():
                logger.info(
                    "Generating detailed issues: %s",
                    dataset_name,
                )

                before = self.total_issues

                try:
                    rows = self.process_dataset(
                        dataset_name,
                        file_name,
                        writer,
                    )

                    dataset_results.append({
                        "dataset_name": dataset_name,
                        "rows_processed": rows,
                        "issues_found": self.total_issues - before,
                        "status": "SUCCESS",
                    })

                except (OSError, csv.Error) as exc:
                    logger.exception(
                        "Issue reporting failed: %s",
                        dataset_name,
                    )

                    dataset_results.append({
                        "dataset_name": dataset_name,
                        "status": "FAILED",
                        "error": str(exc),
                    })

        return report_path, dataset_results


def main():
    """Execute detailed issue reporting."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    reporter = IssueReporter()

    report_path, results = reporter.run()

    print("\n" + "=" * 85)
    print("RISKVERSE AI - DETAILED QUALITY ISSUE REPORT")
    print("=" * 85)

    for result in results:
        print(f"\nDataset: {result['dataset_name']}")
        print(f"Status : {result['status']}")

        if result["status"] == "SUCCESS":
            print(f"Rows processed: {result['rows_processed']:,}")
            print(f"Issues found   : {result['issues_found']:,}")
        else:
            print(f"Error: {result['error']}")

    print("\nIssue category summary:")

    for category, count in sorted(
        reporter.issue_counts.items()
    ):
        print(f"{category}: {count:,}")

    print("\n" + "-" * 85)
    print(f"Total issue occurrences: {reporter.total_issues:,}")
    print(f"Report saved: {report_path}")
    print("Original source datasets were not modified.")
    print("=" * 85)


if __name__ == "__main__":
    main()
