
import csv
from pathlib import Path
from collections import defaultdict

# ============================================================
# RISKVERSE AI
# Step 14: Numerical Feature Missingness & Availability
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = (
    PROJECT_ROOT
    / "02_Data"
    / "01_Original"
    / "credit_risk"
)

OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

SOURCE_FILES = [
    "FOIA_504_FY1991_FY2009_asof_260930.csv",
    "FOIA_504_FY2010_Present_asof_260930.csv",
    "FOIA_7a_FY1991_FY1999_asof_260930.csv",
    "FOIA_7a_FY2000_FY2009_asof_260930.csv",
    "FOIA_7a_FY2010_FY2019_asof_260930.csv",
    "FOIA_7a_FY2020_Present_asof_260930.csv",
]

NUMERIC_FEATURES = [
    "GrossApproval",
    "JobsSupported",
    "TermInMonths",
    "InitialInterestRate",
    "SBAGuaranteedApproval",
    "ThirdPartyDollars",
]

# These fields are program-specific.
EXPECTED_NOT_APPLICABLE = {
    ("504", "InitialInterestRate"),
    ("504", "SBAGuaranteedApproval"),
    ("7A", "ThirdPartyDollars"),
}

MISSING_LABEL = "<MISSING>"

# Overall statistics:
# (program, feature)
overall = defaultdict(
    lambda: {
        "total": 0,
        "missing": 0,
        "valid": 0,
        "zero": 0,
        "positive": 0,
        "negative": 0,
        "invalid": 0,
    }
)

# Year-wise statistics:
# (program, year, feature)
yearly = defaultdict(
    lambda: {
        "total": 0,
        "missing": 0,
        "valid": 0,
        "zero": 0,
        "positive": 0,
        "negative": 0,
        "invalid": 0,
    }
)

# Schema availability:
# (program, feature)
schema_availability = {}

# File-level row totals.
file_summaries = []

# ============================================================
# NUMERIC VALUE PARSER
# ============================================================

def parse_numeric(raw_value):

    if raw_value is None or not raw_value.strip():
        return "MISSING", None

    cleaned = raw_value.strip().replace(",", "")

    try:
        value = float(cleaned)
    except ValueError:
        return "INVALID", None

    return "VALID", value


def update_statistics(stats, classification, value):

    stats["total"] += 1

    if classification == "MISSING":
        stats["missing"] += 1

    elif classification == "INVALID":
        stats["invalid"] += 1

    elif classification == "VALID":

        stats["valid"] += 1

        if value == 0:
            stats["zero"] += 1

        elif value < 0:
            stats["negative"] += 1

        else:
            stats["positive"] += 1


# ============================================================
# INPUT VALIDATION
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for filename in SOURCE_FILES:

    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Source file not found: {path}"
        )

print("=" * 70)
print("RISKVERSE AI - NUMERICAL FEATURE MISSINGNESS")
print("=" * 70)

processed_files = 0
total_rows = 0

# ============================================================
# PROCESS SOURCE FILES
# ============================================================

for filename in SOURCE_FILES:

    path = DATA_DIR / filename

    print(f"\nProcessing: {filename}")

    file_rows = 0

    with open(
        path,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(
                f"Missing CSV header: {filename}"
            )

        actual_columns = set(reader.fieldnames)

        required_columns = {
            "Program",
            "ApprovalFY",
        }

        missing_required = (
            required_columns - actual_columns
        )

        if missing_required:
            raise ValueError(
                f"{filename}: Missing required columns: "
                f"{sorted(missing_required)}"
            )

        # Determine program from source filename/schema.
        for feature in NUMERIC_FEATURES:

            applicable = feature in actual_columns

            if feature == "InitialInterestRate" and applicable:
                if "504" in filename:
                    raise ValueError(
                        f"Unexpected InitialInterestRate "
                        f"in 504 file: {filename}"
                    )

            if feature == "SBAGuaranteedApproval" and applicable:
                if "504" in filename:
                    raise ValueError(
                        f"Unexpected SBAGuaranteedApproval "
                        f"in 504 file: {filename}"
                    )

            if feature == "ThirdPartyDollars" and applicable:
                if "7a" in filename.lower():
                    raise ValueError(
                        f"Unexpected ThirdPartyDollars "
                        f"in 7(a) file: {filename}"
                    )

        for row in reader:

            file_rows += 1

            program = (
                row.get("Program") or ""
            ).strip().upper()

            if program not in {"7A", "504"}:
                raise ValueError(
                    f"Unexpected program '{program}' "
                    f"in {filename}"
                )

            year_text = (
                row.get("ApprovalFY") or ""
            ).strip()

            try:
                year = int(year_text)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid ApprovalFY '{year_text}' "
                    f"in {filename}"
                ) from exc

            for feature in NUMERIC_FEATURES:

                overall_key = (program, feature)
                yearly_key = (program, year, feature)

                applicable = feature in actual_columns

                if not applicable:

                    # Missing from schema means NOT APPLICABLE.
                    if (
                        program,
                        feature,
                    ) not in EXPECTED_NOT_APPLICABLE:
                        raise ValueError(
                            f"Unexpected schema absence: "
                            f"{program} - {feature} in {filename}"
                        )

                    if overall_key not in schema_availability:
                        schema_availability[
                            overall_key
                        ] = False

                    continue

                if overall_key not in schema_availability:
                    schema_availability[
                        overall_key
                    ] = True

                raw_value = row.get(feature)

                classification, value = parse_numeric(
                    raw_value
                )

                update_statistics(
                    overall[overall_key],
                    classification,
                    value,
                )

                update_statistics(
                    yearly[yearly_key],
                    classification,
                    value,
                )

    total_rows += file_rows
    processed_files += 1

    file_summaries.append({
        "SourceFile": filename,
        "RowsProcessed": file_rows,
    })

    print(f"Rows processed: {file_rows:,}")

# ============================================================
# REPORT 1: OVERALL NUMERIC MISSINGNESS
# ============================================================

overall_report = (
    OUTPUT_DIR / "numeric_feature_missingness_overall.csv"
)

overall_fields = [
    "Program",
    "Feature",
    "Applicability",
    "TotalRecords",
    "MissingRecords",
    "ValidRecords",
    "ZeroRecords",
    "PositiveRecords",
    "NegativeRecords",
    "InvalidNumericRecords",
    "MissingPct",
    "ZeroPct",
    "InvalidPct",
]

with open(
    overall_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=overall_fields,
    )

    writer.writeheader()

    for program in ["504", "7A"]:

        for feature in NUMERIC_FEATURES:

            key = (program, feature)

            applicable = schema_availability.get(
                key, False
            )

            if not applicable:

                writer.writerow({
                    "Program": program,
                    "Feature": feature,
                    "Applicability": "NOT APPLICABLE",
                    "TotalRecords": "",
                    "MissingRecords": "",
                    "ValidRecords": "",
                    "ZeroRecords": "",
                    "PositiveRecords": "",
                    "NegativeRecords": "",
                    "InvalidNumericRecords": "",
                    "MissingPct": "",
                    "ZeroPct": "",
                    "InvalidPct": "",
                })

                continue

            stats = overall[key]
            total = stats["total"]

            writer.writerow({
                "Program": program,
                "Feature": feature,
                "Applicability": "APPLICABLE",
                "TotalRecords": total,
                "MissingRecords": stats["missing"],
                "ValidRecords": stats["valid"],
                "ZeroRecords": stats["zero"],
                "PositiveRecords": stats["positive"],
                "NegativeRecords": stats["negative"],
                "InvalidNumericRecords": stats["invalid"],
                "MissingPct": round(
                    stats["missing"] / total * 100, 6
                ) if total else 0,
                "ZeroPct": round(
                    stats["zero"] / total * 100, 6
                ) if total else 0,
                "InvalidPct": round(
                    stats["invalid"] / total * 100, 6
                ) if total else 0,
            })

# ============================================================
# REPORT 2: YEAR-WISE NUMERIC MISSINGNESS
# ============================================================

yearly_report = (
    OUTPUT_DIR / "numeric_feature_missingness_yearly.csv"
)

yearly_fields = [
    "Program",
    "ApprovalFY",
    "Feature",
    "TotalRecords",
    "MissingRecords",
    "ValidRecords",
    "ZeroRecords",
    "PositiveRecords",
    "NegativeRecords",
    "InvalidNumericRecords",
    "MissingPct",
]

with open(
    yearly_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=yearly_fields,
    )

    writer.writeheader()

    for key in sorted(yearly):

        program, year, feature = key
        stats = yearly[key]
        total = stats["total"]

        writer.writerow({
            "Program": program,
            "ApprovalFY": year,
            "Feature": feature,
            "TotalRecords": total,
            "MissingRecords": stats["missing"],
            "ValidRecords": stats["valid"],
            "ZeroRecords": stats["zero"],
            "PositiveRecords": stats["positive"],
            "NegativeRecords": stats["negative"],
            "InvalidNumericRecords": stats["invalid"],
            "MissingPct": round(
                stats["missing"] / total * 100, 6
            ) if total else 0,
        })

# ============================================================
# REPORT 3: FIELD APPLICABILITY
# ============================================================

applicability_report = (
    OUTPUT_DIR / "numeric_feature_applicability.csv"
)

applicability_fields = [
    "Program",
    "Feature",
    "Applicability",
    "ApplicableRecords",
    "NotApplicableRecords",
    "Reason",
]

with open(
    applicability_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=applicability_fields,
    )

    writer.writeheader()

    for program in ["504", "7A"]:

        program_total = sum(
            summary["RowsProcessed"]
            for summary in file_summaries
            if (
                ("504" in summary["SourceFile"])
                if program == "504"
                else ("7a" in summary["SourceFile"].lower())
            )
        )

        for feature in NUMERIC_FEATURES:

            key = (program, feature)
            applicable = schema_availability.get(
                key, False
            )

            if applicable:

                writer.writerow({
                    "Program": program,
                    "Feature": feature,
                    "Applicability": "APPLICABLE",
                    "ApplicableRecords": program_total,
                    "NotApplicableRecords": 0,
                    "Reason": "Field exists in source schema",
                })

            else:

                writer.writerow({
                    "Program": program,
                    "Feature": feature,
                    "Applicability": "NOT APPLICABLE",
                    "ApplicableRecords": 0,
                    "NotApplicableRecords": program_total,
                    "Reason": (
                        "Field absent from the program source schema"
                    ),
                })

# ============================================================
# RECONCILIATION
# ============================================================

reconciliation_passed = True

for key, stats in overall.items():

    expected = (
        stats["missing"]
        + stats["valid"]
        + stats["invalid"]
    )

    if expected != stats["total"]:
        reconciliation_passed = False

    classified = (
        stats["zero"]
        + stats["positive"]
        + stats["negative"]
    )

    if classified != stats["valid"]:
        reconciliation_passed = False

if not reconciliation_passed:
    raise RuntimeError(
        "Numerical feature reconciliation failed."
    )

# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("INVESTIGATION COMPLETED")
print("=" * 70)

print(f"Files processed: {processed_files}")
print(f"Total rows scanned: {total_rows:,}")
print(f"Numerical features investigated: {len(NUMERIC_FEATURES)}")

print("\nGenerated reports:")
print(f"1. {overall_report}")
print(f"2. {yearly_report}")
print(f"3. {applicability_report}")

print("\nReconciliation:")
print(
    f"Numeric classification: "
    f"{'PASS' if reconciliation_passed else 'FAIL'}"
)

print("\nImportant:")
print("- Missing, zero, negative and invalid values are separated.")
print("- Program-specific absent fields are NOT APPLICABLE.")
print("- No imputation or data modification was performed.")
print("- Zero is not automatically treated as missing.")
print("- No outlier removal or transformation was performed.")

print("\nAll processing completed successfully.")
print("=" * 70)
