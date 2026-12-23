
import csv
from pathlib import Path
from collections import defaultdict

# ============================================================
# RISKVERSE AI
# Step 12: Rare Category & Frequency Stability Investigation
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

# Investigation thresholds, not deletion rules.
RARE_COUNT_THRESHOLD = 100
RARE_PERCENT_THRESHOLD = 0.10

# Key: program, feature, original category
program_counts = defaultdict(int)

# Key: program, approval year, feature, original category
yearly_counts = defaultdict(int)

# Key: program, approval year, feature
yearly_totals = defaultdict(int)

# Key: program, feature
program_totals = defaultdict(int)

# ============================================================
# VALIDATE INPUTS
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for filename in SOURCE_FILES:
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Source file not found: {path}"
        )

print("=" * 65)
print("RISKVERSE AI - CATEGORY FREQUENCY STABILITY")
print("=" * 65)

total_rows = 0
processed_files = 0

# ============================================================
# SCAN SOURCE DATA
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

            year = (
                row.get("ApprovalFY") or ""
            ).strip()

            if not program or not year:
                raise ValueError(
                    f"Invalid Program or ApprovalFY in {filename}"
                )

            for feature in FEATURES:

                raw_value = row.get(feature)

                if raw_value is None or not raw_value.strip():
                    category = MISSING_LABEL
                else:
                    category = raw_value

                program_key = (
                    program,
                    feature,
                    category,
                )

                yearly_key = (
                    program,
                    year,
                    feature,
                    category,
                )

                yearly_total_key = (
                    program,
                    year,
                    feature,
                )

                program_total_key = (
                    program,
                    feature,
                )

                program_counts[program_key] += 1
                yearly_counts[yearly_key] += 1

                yearly_totals[yearly_total_key] += 1
                program_totals[program_total_key] += 1

    total_rows += file_rows
    processed_files += 1

    print(f"Rows processed: {file_rows:,}")

# ============================================================
# REPORT 1: PROGRAM-WISE CATEGORY FREQUENCY
# ============================================================

program_report = (
    OUTPUT_DIR / "category_frequency_program_report.csv"
)

program_fields = [
    "Program",
    "Feature",
    "OriginalCategory",
    "RecordCount",
    "ProgramFeatureTotal",
    "FrequencyPct",
    "RareByCount",
    "RareByPercentage",
    "RareInvestigationFlag",
]

with open(
    program_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=program_fields,
    )

    writer.writeheader()

    for key, count in sorted(program_counts.items()):

        program, feature, category = key

        total = program_totals[(program, feature)]

        percentage = count / total * 100

        rare_by_count = count < RARE_COUNT_THRESHOLD
        rare_by_percentage = (
            percentage < RARE_PERCENT_THRESHOLD
        )

        writer.writerow({
            "Program": program,
            "Feature": feature,
            "OriginalCategory": category,
            "RecordCount": count,
            "ProgramFeatureTotal": total,
            "FrequencyPct": round(percentage, 6),
            "RareByCount": rare_by_count,
            "RareByPercentage": rare_by_percentage,
            "RareInvestigationFlag": (
                rare_by_count or rare_by_percentage
            ),
        })

# ============================================================
# REPORT 2: COHORT-WISE CATEGORY FREQUENCY
# ============================================================

yearly_report = (
    OUTPUT_DIR / "category_frequency_yearly_report.csv"
)

yearly_fields = [
    "Program",
    "ApprovalFY",
    "Feature",
    "OriginalCategory",
    "RecordCount",
    "YearFeatureTotal",
    "FrequencyPct",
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

    for key, count in sorted(yearly_counts.items()):

        program, year, feature, category = key

        total = yearly_totals[
            (program, year, feature)
        ]

        percentage = count / total * 100

        writer.writerow({
            "Program": program,
            "ApprovalFY": year,
            "Feature": feature,
            "OriginalCategory": category,
            "RecordCount": count,
            "YearFeatureTotal": total,
            "FrequencyPct": round(percentage, 6),
        })

# ============================================================
# REPORT 3: CATEGORY YEAR PRESENCE STABILITY
# ============================================================

stability_report = (
    OUTPUT_DIR / "category_year_presence_stability.csv"
)

stability_fields = [
    "Program",
    "Feature",
    "OriginalCategory",
    "TotalRecords",
    "ProgramFeatureTotal",
    "OverallFrequencyPct",
    "YearsPresent",
    "TotalYearsObserved",
    "YearPresencePct",
    "MinimumYearlyCount",
    "MaximumYearlyCount",
    "AverageYearlyCountWhenPresent",
    "RareInvestigationFlag",
]

# Collect observed years per program and feature.
observed_years = defaultdict(set)

for program, year, feature in yearly_totals:
    observed_years[(program, feature)].add(year)

with open(
    stability_report,
    "w",
    encoding="utf-8-sig",
    newline="",
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=stability_fields,
    )

    writer.writeheader()

    for key, total_count in sorted(program_counts.items()):

        program, feature, category = key

        program_total = program_totals[
            (program, feature)
        ]

        years = sorted(
            observed_years[(program, feature)],
            key=lambda value: int(value),
        )

        yearly_values = [
            yearly_counts[
                (program, year, feature, category)
            ]
            for year in years
            if (
                program,
                year,
                feature,
                category,
            ) in yearly_counts
        ]

        years_present = len(yearly_values)
        total_years = len(years)

        minimum_count = min(yearly_values)
        maximum_count = max(yearly_values)

        average_count = (
            sum(yearly_values) / years_present
            if years_present
            else 0
        )

        overall_percentage = (
            total_count / program_total * 100
        )

        presence_percentage = (
            years_present / total_years * 100
            if total_years
            else 0
        )

        rare_flag = (
            total_count < RARE_COUNT_THRESHOLD
            or overall_percentage < RARE_PERCENT_THRESHOLD
        )

        writer.writerow({
            "Program": program,
            "Feature": feature,
            "OriginalCategory": category,
            "TotalRecords": total_count,
            "ProgramFeatureTotal": program_total,
            "OverallFrequencyPct": round(
                overall_percentage, 6
            ),
            "YearsPresent": years_present,
            "TotalYearsObserved": total_years,
            "YearPresencePct": round(
                presence_percentage, 6
            ),
            "MinimumYearlyCount": minimum_count,
            "MaximumYearlyCount": maximum_count,
            "AverageYearlyCountWhenPresent": round(
                average_count, 2
            ),
            "RareInvestigationFlag": rare_flag,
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
print(f"Program category records: {len(program_counts):,}")
print(f"Yearly category records: {len(yearly_counts):,}")

print("\nGenerated reports:")

print(f"1. {program_report}")
print(f"2. {yearly_report}")
print(f"3. {stability_report}")

print("\nInvestigation thresholds:")
print(f"Rare count threshold: < {RARE_COUNT_THRESHOLD}")
print(
    "Rare percentage threshold: "
    f"< {RARE_PERCENT_THRESHOLD}%"
)

print("\nImportant:")
print("- Thresholds are investigation flags only.")
print("- No category was deleted or merged.")
print("- Original category labels were preserved.")
print("- Year presence does not imply continuous availability.")
print("- No automatic feature exclusion was performed.")

print("\nAll processing completed successfully.")
print("=" * 65)
