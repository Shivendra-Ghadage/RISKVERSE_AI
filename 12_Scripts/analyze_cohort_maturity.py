
import csv
from pathlib import Path


# ============================================================
# RISKVERSE AI
# DQ-006: Cohort-level Outcome Maturity Assessment
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

METADATA_DIR = PROJECT_ROOT / "02_Data" / "metadata"

INPUT_FILE = (
    METADATA_DIR
    / "program_yearly_status_distribution.csv"
)

OUTPUT_FILE = (
    METADATA_DIR
    / "program_cohort_maturity_report.csv"
)

SNAPSHOT_FY = 2026

REQUIRED_COLUMNS = [
    "Program",
    "ApprovalFY",
    "TotalRecords",
    "CHGOFF",
    "PIF",
    "EXEMPT",
    "CANCLD",
    "COMMIT",
    "NOT_FUNDED",
    "CLOSED",
    "BLANK",
    "OTHER",
    "ResolvedOutcomes",
    "UnresolvedEXEMPT",
    "CancelledRecords",
    "UndisbursedRecords",
    "BlankOrOtherRecords",
    "ResolvedOutcomePct",
    "EXEMPTPct",
    "ExcludedStatusPct",
    "CandidateChargeOffRatePct",
]


def to_int(value, field, row_number):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid integer in row {row_number}, "
            f"field {field}: {value}"
        )


def to_float_or_none(value, field, row_number):
    if value is None or value.strip() == "":
        return None

    try:
        return float(value)
    except ValueError:
        raise ValueError(
            f"Invalid numeric value in row {row_number}, "
            f"field {field}: {value}"
        )


def read_input():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Required input report not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        missing = (
            set(REQUIRED_COLUMNS)
            - set(reader.fieldnames or [])
        )

        if missing:
            raise ValueError(
                f"Missing input report columns: {sorted(missing)}"
            )

        rows = list(reader)

    if len(rows) != 72:
        raise ValueError(
            f"Expected 72 yearly records, found {len(rows)}"
        )

    return rows


def analyze_cohort(row, row_number):
    program = row["Program"].strip().upper()
    year_text = row["ApprovalFY"].strip()

    if program not in ("7A", "504"):
        raise ValueError(
            f"Unexpected program in row {row_number}: {program}"
        )

    if not year_text.isdigit():
        raise ValueError(
            f"Invalid approval year in row {row_number}: {year_text}"
        )

    approval_year = int(year_text)

    if approval_year > SNAPSHOT_FY:
        raise ValueError(
            f"Approval year exceeds snapshot FY in row {row_number}"
        )

    total = to_int(
        row["TotalRecords"], "TotalRecords", row_number
    )

    charge_off = to_int(
        row["CHGOFF"], "CHGOFF", row_number
    )

    paid_in_full = to_int(
        row["PIF"], "PIF", row_number
    )

    exempt = to_int(
        row["EXEMPT"], "EXEMPT", row_number
    )

    cancelled = to_int(
        row["CANCLD"], "CANCLD", row_number
    )

    commit = to_int(
        row["COMMIT"], "COMMIT", row_number
    )

    not_funded = to_int(
        row["NOT_FUNDED"], "NOT_FUNDED", row_number
    )

    closed = to_int(
        row["CLOSED"], "CLOSED", row_number
    )

    blank = to_int(
        row["BLANK"], "BLANK", row_number
    )

    other = to_int(
        row["OTHER"], "OTHER", row_number
    )

    resolved = charge_off + paid_in_full

    undisbursed = commit + not_funded
    excluded = cancelled + undisbursed + closed
    unclassified = blank + other

    # Verify status counts reconcile with total records.
    status_total = (
        charge_off
        + paid_in_full
        + exempt
        + excluded
        + unclassified
    )

    if status_total != total:
        raise ValueError(
            f"Status reconciliation failed in row {row_number}: "
            f"{status_total} != {total}"
        )

    # FY difference is an approximate cohort-age proxy,
    # not an exact loan-level elapsed-time measurement.
    cohort_age = SNAPSHOT_FY - approval_year

    resolved_pct = (
        resolved / total * 100
        if total else 0
    )

    exempt_pct = (
        exempt / total * 100
        if total else 0
    )

    charge_off_rate = (
        charge_off / resolved * 100
        if resolved else None
    )

    output = {
        "Program": program,
        "ApprovalFY": approval_year,
        "SnapshotFY": SNAPSHOT_FY,
        "ApproxCohortAgeFY": cohort_age,
        "TotalRecords": total,
        "CHGOFF": charge_off,
        "PIF": paid_in_full,
        "ResolvedOutcomes": resolved,
        "ResolvedOutcomePct": round(resolved_pct, 4),
        "EXEMPT": exempt,
        "EXEMPTPct": round(exempt_pct, 4),
        "CANCLD": cancelled,
        "UndisbursedRecords": undisbursed,
        "CLOSED": closed,
        "BlankOrOtherRecords": unclassified,
        "CandidateChargeOffRatePct": (
            round(charge_off_rate, 4)
            if charge_off_rate is not None
            else ""
        ),
        "ChargeOffRateStatus": (
            "CALCULATED"
            if resolved > 0
            else "NOT_CALCULABLE_NO_RESOLVED_OUTCOMES"
        ),
    }

    return output


def validate_program_totals(results):
    expected = {
        "504": {
            "TotalRecords": 230665,
            "CHGOFF": 11788,
            "PIF": 115932,
        },
        "7A": {
            "TotalRecords": 1976761,
            "CHGOFF": 222294,
            "PIF": 1189078,
        },
    }

    print("\n" + "=" * 70)
    print("COHORT REPORT RECONCILIATION")
    print("=" * 70)

    for program in sorted(expected):
        actual = {
            "TotalRecords": 0,
            "CHGOFF": 0,
            "PIF": 0,
        }

        for row in results:
            if row["Program"] == program:
                for field in actual:
                    actual[field] += row[field]

        print(f"\nProgram: {program}")

        for field, expected_value in expected[program].items():
            actual_value = actual[field]

            status = (
                "PASS"
                if actual_value == expected_value
                else "FAIL"
            )

            print(
                f"{field}: {actual_value:,} "
                f"| Expected: {expected_value:,} "
                f"| {status}"
            )

            if status == "FAIL":
                raise ValueError(
                    f"Program reconciliation failed: {program} {field}"
                )


def write_report(results):
    if not results:
        raise ValueError("No cohort results available.")

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys())
        )

        writer.writeheader()
        writer.writerows(results)


def main():
    print("=" * 70)
    print("RISKVERSE AI")
    print("DQ-006: Cohort-level Outcome Maturity Assessment")
    print("=" * 70)

    source_rows = read_input()

    results = []

    for row_number, row in enumerate(source_rows, start=2):
        results.append(
            analyze_cohort(row, row_number)
        )

    results.sort(
        key=lambda row: (
            row["Program"],
            row["ApprovalFY"]
        )
    )

    validate_program_totals(results)

    write_report(results)

    print("\n" + "=" * 70)
    print("COHORT MATURITY SUMMARY")
    print("=" * 70)

    for program in ("504", "7A"):
        program_rows = [
            row for row in results
            if row["Program"] == program
        ]

        print(f"\nProgram: {program}")

        for row in program_rows:
            print(
                f"FY {row['ApprovalFY']} | "
                f"Age: {row['ApproxCohortAgeFY']} FY | "
                f"Total: {row['TotalRecords']:,} | "
                f"Resolved: {row['ResolvedOutcomePct']:.2f}% | "
                f"EXEMPT: {row['EXEMPTPct']:.2f}% | "
                f"Candidate rate: "
                f"{row['CandidateChargeOffRatePct'] or 'N/A'}"
            )

    print("\n" + "=" * 70)
    print("REPORT GENERATED")
    print("=" * 70)

    print(OUTPUT_FILE)
    print(f"Records generated: {len(results)}")

    print(
        "\nDQ-006 Step 4 completed successfully."
    )


if __name__ == "__main__":
    main()
