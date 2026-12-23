
import csv
from pathlib import Path
from collections import defaultdict

# ============================================================
# RISKVERSE AI
# Step 11: Historical Category Harmonization Investigation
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

FEATURES = [
    "BusinessAge",
    "BusinessType",
    "CollateralInd",
    "ProcessingMethod",
]

MISSING_LABEL = "<MISSING>"

# Key:
# (program, approval_year, feature, original_category)
detail_counts = defaultdict(
    lambda: {
        "total_records": 0,
        "chgoff": 0,
        "pif": 0,
        "source_files": set(),
    }
)

# Key:
# (program, feature, normalized_category)
program_counts = defaultdict(
    lambda: {
        "total_records": 0,
        "chgoff": 0,
        "pif": 0,
        "original_labels": set(),
        "source_files": set(),
    }
)

# ============================================================
# VALIDATION
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for filename in SOURCE_FILES:
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required source file not found: {file_path}"
        )

print("=" * 65)
print("RISKVERSE AI - CATEGORY HARMONIZATION INVESTIGATION")
print("=" * 65)

total_rows = 0
processed_files = 0

# ============================================================
# PROCESS SOURCE DATA
# ============================================================

for filename in SOURCE_FILES:

    file_path = DATA_DIR / filename

    print(f"\nProcessing: {filename}")

    file_rows = 0

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "Program",
            "ApprovalFY",
            "LoanStatus",
            *FEATURES,
        }

        actual_columns = set(reader.fieldnames or [])
        missing_columns = required_columns - actual_columns

        if missing_columns:
            raise ValueError(
                f"{filename}: Missing required columns: "
                f"{sorted(missing_columns)}"
            )

        for row in reader:

            file_rows += 1

            program = (row.get("Program") or "").strip().upper()

            approval_year = (
                row.get("ApprovalFY") or ""
            ).strip()

            raw_status = (
                row.get("LoanStatus") or ""
            ).strip().upper()

            # Normalize status only for outcome counting.
            status = "".join(raw_status.split())

            is_chgoff = status == "CHGOFF"
            is_pif = status == "PIF"

            for feature in FEATURES:

                raw_value = row.get(feature)

                if raw_value is None or not raw_value.strip():
                    original_category = MISSING_LABEL
                else:
                    # Preserve original nonblank category label.
                    original_category = raw_value

                # Comparison key only.
                # This does NOT change the original category.
                normalized_category = " ".join(
                    original_category.split()
                ).casefold()

                detail_key = (
                    program,
                    approval_year,
                    feature,
                    original_category,
                )

                detail = detail_counts[detail_key]

                detail["total_records"] += 1
                detail["chgoff"] += int(is_chgoff)
                detail["pif"] += int(is_pif)
                detail["source_files"].add(filename)

                program_key = (
                    program,
                    feature,
                    normalized_category,
                )

                aggregate = program_counts[program_key]

                aggregate["total_records"] += 1
                aggregate["chgoff"] += int(is_chgoff)
                aggregate["pif"] += int(is_pif)
                aggregate["original_labels"].add(
                    original_category
                )
                aggregate["source_files"].add(filename)

    total_rows += file_rows
    processed_files += 1

    print(f"Rows processed: {file_rows:,}")

# ============================================================
# REPORT 1: COHORT-WISE CATEGORY DETAIL
# ============================================================

detail_output = (
    OUTPUT_DIR / "category_harmonization_detail.csv"
)

detail_fields = [
    "Program",
    "ApprovalFY",
    "Feature",
    "OriginalCategory",
    "TotalRecords",
    "CHGOFF",
    "PIF",
    "ResolvedRecords",
    "ObservedCHGOFFPct",
    "SourceFileCount",
    "SourceFiles",
]

with open(
    detail_output,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=detail_fields,
    )

    writer.writeheader()

    for key, values in sorted(detail_counts.items()):

        program, year, feature, category = key

        resolved = values["chgoff"] + values["pif"]

        rate = (
            values["chgoff"] / resolved * 100
            if resolved > 0
            else None
        )

        writer.writerow({
            "Program": program,
            "ApprovalFY": year,
            "Feature": feature,
            "OriginalCategory": category,
            "TotalRecords": values["total_records"],
            "CHGOFF": values["chgoff"],
            "PIF": values["pif"],
            "ResolvedRecords": resolved,
            "ObservedCHGOFFPct": (
                round(rate, 6) if rate is not None else ""
            ),
            "SourceFileCount": len(values["source_files"]),
            "SourceFiles": "; ".join(
                sorted(values["source_files"])
            ),
        })

# ============================================================
# REPORT 2: PROGRAM-WISE CATEGORY COMPARISON
# ============================================================

comparison_output = (
    OUTPUT_DIR / "category_harmonization_comparison.csv"
)

comparison_fields = [
    "Program",
    "Feature",
    "NormalizedComparisonKey",
    "OriginalCategoryLabels",
    "OriginalLabelCount",
    "TotalRecords",
    "CHGOFF",
    "PIF",
    "ResolvedRecords",
    "ObservedCHGOFFPct",
    "SourceFileCount",
    "SourceFiles",
]

with open(
    comparison_output,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=comparison_fields,
    )

    writer.writeheader()

    for key, values in sorted(program_counts.items()):

        program, feature, normalized_category = key

        resolved = values["chgoff"] + values["pif"]

        rate = (
            values["chgoff"] / resolved * 100
            if resolved > 0
            else None
        )

        original_labels = sorted(values["original_labels"])

        writer.writerow({
            "Program": program,
            "Feature": feature,
            "NormalizedComparisonKey": normalized_category,
            "OriginalCategoryLabels": " | ".join(
                original_labels
            ),
            "OriginalLabelCount": len(original_labels),
            "TotalRecords": values["total_records"],
            "CHGOFF": values["chgoff"],
            "PIF": values["pif"],
            "ResolvedRecords": resolved,
            "ObservedCHGOFFPct": (
                round(rate, 6) if rate is not None else ""
            ),
            "SourceFileCount": len(values["source_files"]),
            "SourceFiles": "; ".join(
                sorted(values["source_files"])
            ),
        })

# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 65)
print("INVESTIGATION COMPLETED")
print("=" * 65)

print(f"Files processed: {processed_files}")
print(f"Total rows scanned: {total_rows:,}")
print(f"Features investigated: {len(FEATURES)}")
print(f"Cohort-level category combinations: {len(detail_counts):,}")
print(f"Program-level comparison combinations: {len(program_counts):,}")

print("\nGenerated reports:")

print(f"1. {detail_output}")
print(f"2. {comparison_output}")

print("\nImportant:")
print("- Original category labels have been preserved.")
print("- Normalized keys are for comparison only.")
print("- No category has been merged, renamed or deleted.")
print("- CHGOFF/PIF rates are descriptive, not predictive.")

print("\nAll processing completed successfully.")
print("=" * 65)
