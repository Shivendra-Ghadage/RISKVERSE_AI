
import csv
from pathlib import Path
from collections import defaultdict

# ============================================================
# RISKVERSE AI
# Step 13: Categorical Missingness & Unseen Category Analysis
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

# Historical reference window and later comparison window.
REFERENCE_END_YEAR = 2019
COMPARISON_START_YEAR = 2020

# Program-wise category sets.
reference_categories = defaultdict(set)
comparison_categories = defaultdict(set)

# Missingness counts.
missing_counts = defaultdict(int)
total_counts = defaultdict(int)

# Year-wise missingness.
yearly_missing_counts = defaultdict(int)
yearly_total_counts = defaultdict(int)

# Category frequency by year.
yearly_category_counts = defaultdict(int)

# ============================================================
# VALIDATE INPUT FILES
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for filename in SOURCE_FILES:
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Source file not found: {path}"
        )

print("=" * 70)
print("RISKVERSE AI - CATEGORICAL MISSINGNESS & UNSEEN ANALYSIS")
print("=" * 70)

processed_files = 0
total_rows = 0

# ============================================================
# PROCESS SIX SOURCE FILES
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

        required_columns = {
            "Program",
            "ApprovalFY",
            *FEATURES,
        }

        actual_columns = set(reader.fieldnames or [])
        missing_columns = required_columns - actual_columns

        if missing_columns:
            raise ValueError(
                f"{filename}: Missing columns: "
                f"{sorted(missing_columns)}"
            )

        for row in reader:

            file_rows += 1

            program = (
                row.get("Program") or ""
            ).strip().upper()

            year_text = (
                row.get("ApprovalFY") or ""
            ).strip()

            if not program or not year_text:
                raise ValueError(
                    f"Invalid Program or ApprovalFY in {filename}"
                )

            try:
                year = int(year_text)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid ApprovalFY: {year_text} in {filename}"
                ) from exc

            for feature in FEATURES:

                raw_value = row.get(feature)

                total_key = (program, feature)
                yearly_key = (program, year, feature)

                total_counts[total_key] += 1
                yearly_total_counts[yearly_key] += 1

                if raw_value is None or not raw_value.strip():

                    missing_counts[total_key] += 1
                    yearly_missing_counts[yearly_key] += 1

                    continue

                # Preserve original nonblank category label.
                category = raw_value

                category_key = (
                    program,
                    feature,
                    category,
                )

                yearly_category_key = (
                    program,
                    year,
                    feature,
                    category,
                )

                yearly_category_counts[yearly_category_key] += 1

                if year <= REFERENCE_END_YEAR:
                    reference_categories[
                        (program, feature)
                    ].add(category)

                elif year >= COMPARISON_START_YEAR:
                    comparison_categories[
                        (program, feature)
                    ].add(category)

    total_rows += file_rows
    processed_files += 1

    print(f"Rows processed: {file_rows:,}")

# ============================================================
# REPORT 1: OVERALL MISSINGNESS
# ============================================================

overall_report = (
    OUTPUT_DIR / "categorical_missingness_overall.csv"
)

overall_fields = [
    "Program",
    "Feature",
    "TotalRecords",
    "MissingRecords",
    "NonMissingRecords",
    "MissingPct",
    "NonMissingPct",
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

    for key in sorted(total_counts):

        program, feature = key

        total = total_counts[key]
        missing = missing_counts[key]
        non_missing = total - missing

        writer.writerow({
            "Program": program,
            "Feature": feature,
            "TotalRecords": total,
            "MissingRecords": missing,
            "NonMissingRecords": non_missing,
            "MissingPct": round(
                missing / total * 100, 6
            ),
            "NonMissingPct": round(
                non_missing / total * 100, 6
            ),
        })

# ============================================================
# REPORT 2: YEAR-WISE MISSINGNESS
# ============================================================

yearly_missing_report = (
    OUTPUT_DIR / "categorical_missingness_yearly.csv"
)

yearly_fields = [
    "Program",
    "ApprovalFY",
    "Feature",
    "TotalRecords",
    "MissingRecords",
    "NonMissingRecords",
    "MissingPct",
]

with open(
    yearly_missing_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=yearly_fields,
    )

    writer.writeheader()

    for key in sorted(yearly_total_counts):

        program, year, feature = key

        total = yearly_total_counts[key]
        missing = yearly_missing_counts[key]
        non_missing = total - missing

        writer.writerow({
            "Program": program,
            "ApprovalFY": year,
            "Feature": feature,
            "TotalRecords": total,
            "MissingRecords": missing,
            "NonMissingRecords": non_missing,
            "MissingPct": round(
                missing / total * 100, 6
            ),
        })

# ============================================================
# REPORT 3: HISTORICAL UNSEEN CATEGORY COMPARISON
# ============================================================

unseen_report = (
    OUTPUT_DIR / "categorical_unseen_category_report.csv"
)

unseen_fields = [
    "Program",
    "Feature",
    "ReferencePeriod",
    "ComparisonPeriod",
    "ReferenceCategoryCount",
    "ComparisonCategoryCount",
    "UnseenCategoryCount",
    "UnseenCategories",
    "ReferenceOnlyCategoryCount",
    "ReferenceOnlyCategories",
]

with open(
    unseen_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=unseen_fields,
    )

    writer.writeheader()

    all_keys = sorted(
        set(reference_categories) |
        set(comparison_categories)
    )

    for key in all_keys:

        program, feature = key

        reference = reference_categories[key]
        comparison = comparison_categories[key]

        unseen = comparison - reference
        reference_only = reference - comparison

        writer.writerow({
            "Program": program,
            "Feature": feature,
            "ReferencePeriod": (
                f"1991-{REFERENCE_END_YEAR}"
            ),
            "ComparisonPeriod": (
                f"{COMPARISON_START_YEAR}-2026"
            ),
            "ReferenceCategoryCount": len(reference),
            "ComparisonCategoryCount": len(comparison),
            "UnseenCategoryCount": len(unseen),
            "UnseenCategories": " | ".join(sorted(unseen)),
            "ReferenceOnlyCategoryCount": len(reference_only),
            "ReferenceOnlyCategories": " | ".join(
                sorted(reference_only)
            ),
        })

# ============================================================
# REPORT 4: YEAR-WISE CATEGORY AVAILABILITY
# ============================================================

availability_report = (
    OUTPUT_DIR / "categorical_yearly_availability.csv"
)

availability_fields = [
    "Program",
    "ApprovalFY",
    "Feature",
    "OriginalCategory",
    "RecordCount",
    "YearFeatureTotal",
    "FrequencyPct",
]

with open(
    availability_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=availability_fields,
    )

    writer.writeheader()

    for key, count in sorted(yearly_category_counts.items()):

        program, year, feature, category = key

        total = yearly_total_counts[
            (program, year, feature)
        ]

        writer.writerow({
            "Program": program,
            "ApprovalFY": year,
            "Feature": feature,
            "OriginalCategory": category,
            "RecordCount": count,
            "YearFeatureTotal": total,
            "FrequencyPct": round(
                count / total * 100, 6
            ),
        })

# ============================================================
# RECONCILIATION CHECKS
# ============================================================

reconciliation_passed = True

for key, total in total_counts.items():

    missing = missing_counts[key]

    if missing > total:
        reconciliation_passed = False

for key, total in yearly_total_counts.items():

    missing = yearly_missing_counts[key]

    if missing > total:
        reconciliation_passed = False

if not reconciliation_passed:
    raise RuntimeError(
        "Missingness reconciliation failed."
    )

# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("INVESTIGATION COMPLETED")
print("=" * 70)

print(f"Files processed: {processed_files}")
print(f"Total rows scanned: {total_rows:,}")
print(f"Features investigated: {len(FEATURES)}")

print("\nHistorical comparison periods:")
print(f"Reference: 1991-{REFERENCE_END_YEAR}")
print(f"Comparison: {COMPARISON_START_YEAR}-2026")

print("\nGenerated reports:")
print(f"1. {overall_report}")
print(f"2. {yearly_missing_report}")
print(f"3. {unseen_report}")
print(f"4. {availability_report}")

print("\nReconciliation:")
print(f"Missingness checks: {'PASS' if reconciliation_passed else 'FAIL'}")

print("\nImportant:")
print("- Original category labels were preserved.")
print("- Missing values were not imputed.")
print("- No category was merged or deleted.")
print("- Unseen means absent from the selected historical reference period.")
print("- Historical comparison is not a substitute for a deployment-time test.")

print("\nAll processing completed successfully.")
print("=" * 70)
