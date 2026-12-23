
import csv
import math
from pathlib import Path
from collections import defaultdict


# ============================================================
# RISKVERSE AI
# Step 16: Numerical Outlier and Anomaly Investigation
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = (
    PROJECT_ROOT
    / "02_Data"
    / "01_Original"
    / "credit_risk"
)

METADATA_DIR = PROJECT_ROOT / "02_Data" / "metadata"

INPUT_REPORT = (
    METADATA_DIR / "numeric_distribution_extremes.csv"
)

OUTPUT_REPORT = (
    METADATA_DIR / "numeric_extreme_context_report.csv"
)

SOURCE_FILES = [
    "FOIA_504_FY1991_FY2009_asof_260930.csv",
    "FOIA_504_FY2010_Present_asof_260930.csv",
    "FOIA_7a_FY1991_FY1999_asof_260930.csv",
    "FOIA_7a_FY2000_FY2009_asof_260930.csv",
    "FOIA_7a_FY2010_FY2019_asof_260930.csv",
    "FOIA_7a_FY2020_Present_asof_260930.csv",
]

CONTEXT_FIELDS = [
    "AsOfDate",
    "ApprovalDate",
    "ApprovalFY",
    "FirstDisbursementDate",
    "LoanStatus",
    "PaidInFullDate",
    "ChargeOffDate",
    "GrossChargeOffAmount",
    "GrossApproval",
    "SBAGuaranteedApproval",
    "ThirdPartyDollars",
    "JobsSupported",
    "TermInMonths",
    "InitialInterestRate",
    "BusinessAge",
    "BusinessType",
    "ProcessingMethod",
    "NaicsCode",
    "CollateralInd",
    "RevolverStatus",
    "SoldSecMrktInd",
]


# ============================================================
# NUMERIC PARSER
# ============================================================

def parse_numeric(value):

    if value is None or not value.strip():
        return None

    try:
        number = float(value.strip().replace(",", ""))
    except ValueError:
        return None

    if not math.isfinite(number):
        return None

    return number


# ============================================================
# VALIDATE INPUT FILES
# ============================================================

if not INPUT_REPORT.exists():
    raise FileNotFoundError(
        f"Extreme-value report not found: {INPUT_REPORT}"
    )

for filename in SOURCE_FILES:

    source_path = DATA_DIR / filename

    if not source_path.exists():
        raise FileNotFoundError(
            f"Source dataset not found: {source_path}"
        )


# ============================================================
# LOAD EXTREME-VALUE REFERENCES
# ============================================================

print("=" * 70)
print("RISKVERSE AI - NUMERICAL EXTREME CONTEXT INVESTIGATION")
print("=" * 70)

extreme_records = []

with open(
    INPUT_REPORT,
    "r",
    encoding="utf-8-sig",
    newline="",
) as file:

    reader = csv.DictReader(file)

    required_fields = {
        "Program",
        "Feature",
        "ExtremeType",
        "Rank",
        "Value",
        "SourceFile",
        "SourceRow",
    }

    missing_fields = (
        required_fields - set(reader.fieldnames or [])
    )

    if missing_fields:
        raise ValueError(
            f"Missing report columns: {sorted(missing_fields)}"
        )

    for report_order, row in enumerate(reader):

        source_file = (row["SourceFile"] or "").strip()

        if source_file not in SOURCE_FILES:
            raise ValueError(
                f"Unexpected source file reference: {source_file}"
            )

        try:
            source_row = int(row["SourceRow"])
            expected_value = float(row["Value"])
            rank = int(row["Rank"])
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Invalid extreme reference: {row}"
            ) from exc

        if source_row < 2:
            raise ValueError(
                f"Invalid source row number: {source_row}"
            )

        extreme_records.append({
            "ReportOrder": report_order,
            "Program": (row["Program"] or "").strip().upper(),
            "Feature": (row["Feature"] or "").strip(),
            "ExtremeType": (row["ExtremeType"] or "").strip(),
            "Rank": rank,
            "ExtremeValue": expected_value,
            "SourceFile": source_file,
            "SourceRow": source_row,
        })


if not extreme_records:
    raise RuntimeError(
        "No extreme-value references found."
    )


# ============================================================
# GROUP REFERENCES BY SOURCE FILE AND ROW
# ============================================================

requests_by_file = defaultdict(lambda: defaultdict(list))

for record in extreme_records:

    requests_by_file[record["SourceFile"]][
        record["SourceRow"]
    ].append(record)


print(f"\nExtreme references loaded: {len(extreme_records):,}")
print(f"Source files to inspect: {len(SOURCE_FILES)}")


# ============================================================
# PREPARE OUTPUT
# ============================================================

output_rows = []

source_rows_scanned = 0
source_records_found = 0

matched_values = 0
mismatched_values = 0
program_mismatches = 0
missing_source_rows = 0


# ============================================================
# INSPECT ORIGINAL SOURCE ROWS
# ============================================================

for filename in SOURCE_FILES:

    required_rows = requests_by_file.get(filename, {})

    if not required_rows:
        continue

    source_path = DATA_DIR / filename

    print(f"\nInspecting: {filename}")

    found_rows = set()

    with open(
        source_path,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        available_columns = set(reader.fieldnames or [])

        if "Program" not in available_columns:
            raise ValueError(
                f"Program column missing in {filename}"
            )

        for actual_row_number, source_record in enumerate(
            reader,
            start=2,
        ):

            source_rows_scanned += 1

            if actual_row_number not in required_rows:
                continue

            found_rows.add(actual_row_number)
            source_records_found += 1

            actual_program = (
                source_record.get("Program") or ""
            ).strip().upper()

            for reference in required_rows[actual_row_number]:

                feature = reference["Feature"]

                source_value_raw = source_record.get(feature)

                source_value = parse_numeric(
                    source_value_raw
                )

                expected_value = reference["ExtremeValue"]

                program_matches = (
                    actual_program == reference["Program"]
                )

                if not program_matches:
                    program_mismatches += 1

                value_matches = (
                    source_value is not None
                    and math.isclose(
                        source_value,
                        expected_value,
                        rel_tol=1e-9,
                        abs_tol=1e-8,
                    )
                )

                if value_matches:
                    matched_values += 1
                else:
                    mismatched_values += 1

                if not program_matches:
                    verification_status = "PROGRAM_MISMATCH"

                elif source_value is None:
                    verification_status = "SOURCE_VALUE_MISSING"

                elif not value_matches:
                    verification_status = "VALUE_MISMATCH"

                else:
                    verification_status = "VERIFIED"

                output = {
                    "ReportOrder": reference["ReportOrder"],
                    "Program": reference["Program"],
                    "SourceProgram": actual_program,
                    "Feature": feature,
                    "ExtremeType": reference["ExtremeType"],
                    "Rank": reference["Rank"],
                    "ExtremeValue": expected_value,
                    "SourceValue": source_value_raw,
                    "SourceFile": filename,
                    "SourceRow": actual_row_number,
                    "ProgramMatch": program_matches,
                    "ValueMatch": value_matches,
                    "VerificationStatus": verification_status,
                }

                for context_field in CONTEXT_FIELDS:

                    output[context_field] = (
                        source_record.get(context_field, "")
                        if context_field in available_columns
                        else ""
                    )

                output_rows.append(output)

    # Identify references whose source rows were not found.
    for requested_row, references in required_rows.items():

        if requested_row in found_rows:
            continue

        for reference in references:

            missing_source_rows += 1

            output = {
                "ReportOrder": reference["ReportOrder"],
                "Program": reference["Program"],
                "SourceProgram": "",
                "Feature": reference["Feature"],
                "ExtremeType": reference["ExtremeType"],
                "Rank": reference["Rank"],
                "ExtremeValue": reference["ExtremeValue"],
                "SourceValue": "",
                "SourceFile": filename,
                "SourceRow": requested_row,
                "ProgramMatch": False,
                "ValueMatch": False,
                "VerificationStatus": "SOURCE_ROW_NOT_FOUND",
            }

            for context_field in CONTEXT_FIELDS:
                output[context_field] = ""

            output_rows.append(output)

    print(
        f"Requested rows: {len(required_rows):,} | "
        f"Found rows: {len(found_rows):,}"
    )


# ============================================================
# SORT OUTPUT BY ORIGINAL REPORT ORDER
# ============================================================

output_rows.sort(
    key=lambda row: row["ReportOrder"]
)


# ============================================================
# WRITE CONTEXT REPORT
# ============================================================

output_fields = [
    "ReportOrder",
    "Program",
    "SourceProgram",
    "Feature",
    "ExtremeType",
    "Rank",
    "ExtremeValue",
    "SourceValue",
    "SourceFile",
    "SourceRow",
    "ProgramMatch",
    "ValueMatch",
    "VerificationStatus",
] + CONTEXT_FIELDS

with open(
    OUTPUT_REPORT,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=output_fields,
    )

    writer.writeheader()
    writer.writerows(output_rows)


# ============================================================
# FINAL VALIDATION
# ============================================================

verified_count = sum(
    row["VerificationStatus"] == "VERIFIED"
    for row in output_rows
)

failed_count = len(output_rows) - verified_count

validation_passed = (
    len(output_rows) == len(extreme_records)
    and verified_count == len(extreme_records)
    and failed_count == 0
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("NUMERICAL EXTREME CONTEXT INVESTIGATION COMPLETED")
print("=" * 70)

print(f"Extreme references loaded: {len(extreme_records):,}")
print(f"Source rows scanned: {source_rows_scanned:,}")
print(f"Source records found: {source_records_found:,}")
print(f"Verified references: {verified_count:,}")
print(f"Value mismatches or missing values: {mismatched_values:,}")
print(f"Program mismatches: {program_mismatches:,}")
print(f"Source rows not found: {missing_source_rows:,}")
print(f"Total output records: {len(output_rows):,}")

print("\nGenerated report:")
print(OUTPUT_REPORT)

print("\nValidation:")
print(
    f"Source reference verification: "
    f"{'PASS' if validation_passed else 'REVIEW REQUIRED'}"
)

print("\nImportant:")
print("- Original source datasets were not modified.")
print("- No numerical values were deleted or transformed.")
print("- Extreme values are not automatically classified as errors.")
print("- Business validity decisions remain pending manual review.")

print("\nInvestigation completed.")
print("=" * 70)
