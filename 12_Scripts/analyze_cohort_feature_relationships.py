
import csv
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = (
    PROJECT_ROOT
    / "02_Data"
    / "01_Original"
    / "credit_risk"
)

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

OUTPUT_FILE = (
    OUTPUT_DIR
    / "cohort_feature_relationships_report.csv"
)

SUMMARY_FILE = (
    OUTPUT_DIR
    / "cohort_feature_relationships_summary.csv"
)

FEATURES = [
    "BusinessAge",
    "BusinessType",
    "CollateralInd",
    "ProcessingMethod"
]

EXPECTED_PROGRAMS = {"7A", "504"}


def normalize_status(value):
    value = (value or "").strip().upper()
    value = "".join(value.split())

    if value == "CHGOFF":
        return "CHGOFF"

    if value == "PIF":
        return "PIF"

    return None


def normalize_category(value):
    value = (value or "").strip()

    if not value:
        return "MISSING"

    return value.upper()


def main():

    if not DATA_DIR.exists():
        raise FileNotFoundError(DATA_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_files = sorted(DATA_DIR.glob("*.csv"))

    if len(csv_files) != 6:
        raise ValueError(
            f"Expected 6 source CSV files, found {len(csv_files)}"
        )

    # Key: Program, ApprovalFY, Feature, Category
    cohort_counts = defaultdict(
        lambda: {
            "CHGOFF": 0,
            "PIF": 0
        }
    )

    # Reconciliation by program and approval year
    cohort_reconciliation = defaultdict(
        lambda: {
            "CHGOFF": 0,
            "PIF": 0
        }
    )

    processed_files = 0
    total_rows = 0
    resolved_rows = 0

    for file_path in csv_files:

        print(f"\nProcessing: {file_path.name}")

        with file_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "Program",
                "ApprovalFY",
                "LoanStatus",
                *FEATURES
            }

            missing_columns = (
                required_columns - set(reader.fieldnames or [])
            )

            if missing_columns:
                raise ValueError(
                    f"{file_path.name}: Missing columns "
                    f"{sorted(missing_columns)}"
                )

            file_rows = 0
            file_resolved = 0

            for row in reader:

                file_rows += 1
                total_rows += 1

                program = (
                    row.get("Program") or ""
                ).strip().upper()

                if program not in EXPECTED_PROGRAMS:
                    raise ValueError(
                        f"Unexpected program {program} "
                        f"in {file_path.name}"
                    )

                approval_year_text = (
                    row.get("ApprovalFY") or ""
                ).strip()

                try:
                    approval_year = int(approval_year_text)
                except ValueError:
                    raise ValueError(
                        f"Invalid ApprovalFY: {approval_year_text} "
                        f"in {file_path.name}"
                    )

                status = normalize_status(
                    row.get("LoanStatus")
                )

                if status is None:
                    continue

                file_resolved += 1
                resolved_rows += 1

                cohort_key = (program, approval_year)

                cohort_reconciliation[cohort_key][status] += 1

                for feature in FEATURES:

                    category = normalize_category(
                        row.get(feature)
                    )

                    key = (
                        program,
                        approval_year,
                        feature,
                        category
                    )

                    cohort_counts[key][status] += 1

            print(f"Rows scanned: {file_rows:,}")
            print(f"Resolved rows: {file_resolved:,}")

        processed_files += 1

    # Build detailed output
    report_rows = []

    for key, values in sorted(cohort_counts.items()):

        program, approval_year, feature, category = key

        chargeoffs = values["CHGOFF"]
        pif = values["PIF"]

        resolved = chargeoffs + pif

        rate = (
            round((chargeoffs / resolved) * 100, 4)
            if resolved > 0
            else None
        )

        report_rows.append({
            "Program": program,
            "ApprovalFY": approval_year,
            "Feature": feature,
            "Category": category,
            "CHGOFF": chargeoffs,
            "PIF": pif,
            "ResolvedRecords": resolved,
            "ObservedCHGOFFPct": rate
        })

    report_fields = [
        "Program",
        "ApprovalFY",
        "Feature",
        "Category",
        "CHGOFF",
        "PIF",
        "ResolvedRecords",
        "ObservedCHGOFFPct"
    ]

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=report_fields
        )

        writer.writeheader()
        writer.writerows(report_rows)

    # Build program-year reconciliation summary
    summary_rows = []

    for (program, approval_year), values in sorted(
        cohort_reconciliation.items()
    ):

        chargeoffs = values["CHGOFF"]
        pif = values["PIF"]

        summary_rows.append({
            "Program": program,
            "ApprovalFY": approval_year,
            "CHGOFF": chargeoffs,
            "PIF": pif,
            "ResolvedRecords": chargeoffs + pif
        })

    summary_fields = [
        "Program",
        "ApprovalFY",
        "CHGOFF",
        "PIF",
        "ResolvedRecords"
    ]

    with SUMMARY_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=summary_fields
        )

        writer.writeheader()
        writer.writerows(summary_rows)

    # Validation
    for row in summary_rows:

        key = (
            row["Program"],
            row["ApprovalFY"]
        )

        feature_total = sum(
            item["ResolvedRecords"]
            for item in report_rows
            if (
                item["Program"] == key[0]
                and item["ApprovalFY"] == key[1]
                and item["Feature"] == FEATURES[0]
            )
        )

        if feature_total != row["ResolvedRecords"]:
            raise ValueError(
                f"Feature reconciliation failed for {key}: "
                f"{feature_total} != {row['ResolvedRecords']}"
            )

    print("\n" + "=" * 60)
    print("COHORT FEATURE RELATIONSHIP ANALYSIS COMPLETED")
    print("=" * 60)

    print(f"Files processed: {processed_files}")
    print(f"Total rows scanned: {total_rows:,}")
    print(f"Resolved rows: {resolved_rows:,}")
    print(f"Program-year cohorts: {len(summary_rows)}")
    print(f"Feature-category records: {len(report_rows):,}")

    print(f"\nDetailed report: {OUTPUT_FILE}")
    print(f"Summary report: {SUMMARY_FILE}")

    print("\nReconciliation: PASSED")


if __name__ == "__main__":
    main()
