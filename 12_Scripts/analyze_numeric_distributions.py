
import csv
import math
import heapq
import random
import hashlib

from pathlib import Path


# ============================================================
# RISKVERSE AI
# Step 15: Numerical Distribution Investigation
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
    "GrossApproval",
    "JobsSupported",
    "TermInMonths",
    "InitialInterestRate",
    "SBAGuaranteedApproval",
    "ThirdPartyDollars",
]

EXPECTED_NOT_APPLICABLE = {
    ("504", "InitialInterestRate"),
    ("504", "SBAGuaranteedApproval"),
    ("7A", "ThirdPartyDollars"),
}

OVERALL_SAMPLE_SIZE = 50000
YEARLY_SAMPLE_SIZE = 10000
EXTREME_LIMIT = 100
RANDOM_SEED = 20261222


# ============================================================
# NUMERIC PARSER
# ============================================================

def parse_numeric(raw_value):

    if raw_value is None or not raw_value.strip():
        return "MISSING", None

    cleaned = raw_value.strip().replace(",", "")

    try:
        value = float(cleaned)
    except ValueError:
        return "INVALID", None

    if not math.isfinite(value):
        return "INVALID", None

    return "VALID", value


# ============================================================
# REPRODUCIBLE RANDOM SEED
# ============================================================

def get_bucket_seed(key):

    text = "|".join(str(item) for item in key)

    digest = hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()

    return RANDOM_SEED + int(digest[:12], 16)


# ============================================================
# BUCKET INITIALIZATION
# ============================================================

def new_bucket(key, sample_limit):

    return {
        "key": key,
        "sample_limit": sample_limit,
        "rng": random.Random(get_bucket_seed(key)),
        "sample": [],

        "total": 0,
        "missing": 0,
        "invalid": 0,
        "valid": 0,

        "zero": 0,
        "negative": 0,
        "positive": 0,

        # Online full-data statistics
        "mean": 0.0,
        "m2": 0.0,
        "m3": 0.0,

        "min": None,
        "max": None,

        # Exact extreme values
        "smallest": [],
        "largest": [],
    }


# ============================================================
# WELFORD ONLINE STATISTICS
# ============================================================

def update_full_statistics(bucket, value):

    # valid is already incremented in update_bucket.
    n = bucket["valid"]

    old_mean = bucket["mean"]
    old_m2 = bucket["m2"]
    old_m3 = bucket["m3"]

    delta = value - old_mean
    delta_n = delta / n
    delta_n_squared = delta_n * delta_n

    term = delta * delta_n * (n - 1)

    new_mean = old_mean + delta_n

    # Correct online third central moment update.
    new_m3 = (
        old_m3
        + term * delta_n * (n - 2)
        - 3 * delta_n * old_m2
    )

    new_m2 = old_m2 + term

    bucket["mean"] = new_mean
    bucket["m2"] = new_m2
    bucket["m3"] = new_m3

    if bucket["min"] is None or value < bucket["min"]:
        bucket["min"] = value

    if bucket["max"] is None or value > bucket["max"]:
        bucket["max"] = value


# ============================================================
# RESERVOIR SAMPLING
# ============================================================

def update_reservoir(bucket, value):

    sample = bucket["sample"]
    limit = bucket["sample_limit"]

    seen = bucket["valid"]

    if len(sample) < limit:
        sample.append(value)
        return

    position = bucket["rng"].randrange(seen)

    if position < limit:
        sample[position] = value


# ============================================================
# EXACT EXTREME VALUE RETENTION
# ============================================================

def update_extremes(bucket, value, filename, source_row):

    # Retain the smallest values.
    smallest_item = (
        -value,
        filename,
        source_row,
    )

    heapq.heappush(
        bucket["smallest"],
        smallest_item,
    )

    if len(bucket["smallest"]) > EXTREME_LIMIT:
        heapq.heappop(bucket["smallest"])

    # Retain the largest values.
    largest_item = (
        value,
        filename,
        source_row,
    )

    heapq.heappush(
        bucket["largest"],
        largest_item,
    )

    if len(bucket["largest"]) > EXTREME_LIMIT:
        heapq.heappop(bucket["largest"])


# ============================================================
# UPDATE BUCKET
# ============================================================

def update_bucket(
    bucket,
    classification,
    value,
    filename,
    source_row,
):

    bucket["total"] += 1

    if classification == "MISSING":
        bucket["missing"] += 1
        return

    if classification == "INVALID":
        bucket["invalid"] += 1
        return

    bucket["valid"] += 1

    if value == 0:
        bucket["zero"] += 1

    elif value < 0:
        bucket["negative"] += 1

    else:
        bucket["positive"] += 1

    update_full_statistics(bucket, value)
    update_reservoir(bucket, value)

    update_extremes(
        bucket,
        value,
        filename,
        source_row,
    )


# ============================================================
# PERCENTILE FUNCTION
# ============================================================

def percentile(sorted_values, percentage):

    if not sorted_values:
        return None

    position = (
        (len(sorted_values) - 1)
        * percentage
        / 100
    )

    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return sorted_values[lower]

    weight = position - lower

    return (
        sorted_values[lower] * (1 - weight)
        + sorted_values[upper] * weight
    )


# ============================================================
# FULL DATA + SAMPLE STATISTICS
# ============================================================

def calculate_statistics(bucket):

    valid_count = bucket["valid"]

    # Preserve counts when no valid numeric values exist.
    if valid_count == 0:

        return {
            "TotalRecords": bucket["total"],
            "ValidRecords": 0,
            "MissingRecords": bucket["missing"],
            "InvalidRecords": bucket["invalid"],

            "MeanFullData": None,
            "PopulationStdDevFullData": None,
            "MinFullData": None,
            "MaxFullData": None,
            "SkewnessFullData": None,

            "SampleSize": 0,

            "P01Sample": None,
            "P05Sample": None,
            "P25Sample": None,
            "MedianSample": None,
            "P75Sample": None,
            "P90Sample": None,
            "P95Sample": None,
            "P99Sample": None,

            "IQRSample": None,
            "LowerIQRFenceSample": None,
            "UpperIQRFenceSample": None,

            "IQRFlagCountSample": 0,
            "IQRFlagPctSample": None,

            "ExtremeFlagCountSample": 0,
            "ExtremeFlagPctSample": None,
        }

    mean = bucket["mean"]

    population_variance = (
        bucket["m2"] / valid_count
    )

    population_variance = max(
        population_variance,
        0.0,
    )

    std_dev = math.sqrt(population_variance)

    if std_dev > 0:

        skewness = (
            bucket["m3"] / valid_count
        ) / (std_dev ** 3)

    else:
        skewness = 0.0

    sample_sorted = sorted(bucket["sample"])

    q1 = percentile(sample_sorted, 25)
    median = percentile(sample_sorted, 50)
    q3 = percentile(sample_sorted, 75)

    iqr = q3 - q1

    lower_fence = q1 - 1.5 * iqr
    upper_fence = q3 + 1.5 * iqr

    lower_extreme_fence = q1 - 3 * iqr
    upper_extreme_fence = q3 + 3 * iqr

    sample_iqr_count = sum(
        value < lower_fence or value > upper_fence
        for value in sample_sorted
    )

    sample_extreme_count = sum(
        value < lower_extreme_fence
        or value > upper_extreme_fence
        for value in sample_sorted
    )

    sample_size = len(sample_sorted)

    return {
        "TotalRecords": bucket["total"],
        "ValidRecords": valid_count,
        "MissingRecords": bucket["missing"],
        "InvalidRecords": bucket["invalid"],

        "MeanFullData": mean,
        "PopulationStdDevFullData": std_dev,
        "MinFullData": bucket["min"],
        "MaxFullData": bucket["max"],
        "SkewnessFullData": skewness,

        "SampleSize": sample_size,

        "P01Sample": percentile(sample_sorted, 1),
        "P05Sample": percentile(sample_sorted, 5),
        "P25Sample": q1,
        "MedianSample": median,
        "P75Sample": q3,
        "P90Sample": percentile(sample_sorted, 90),
        "P95Sample": percentile(sample_sorted, 95),
        "P99Sample": percentile(sample_sorted, 99),

        "IQRSample": iqr,
        "LowerIQRFenceSample": lower_fence,
        "UpperIQRFenceSample": upper_fence,

        "IQRFlagCountSample": sample_iqr_count,
        "IQRFlagPctSample": (
            sample_iqr_count / sample_size * 100
        ),

        "ExtremeFlagCountSample": sample_extreme_count,
        "ExtremeFlagPctSample": (
            sample_extreme_count / sample_size * 100
        ),
    }


# ============================================================
# CSV WRITER
# ============================================================

def write_csv(path, fields, rows):

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# INITIALIZATION
# ============================================================

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

for filename in SOURCE_FILES:

    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Source file not found: {path}"
        )

overall_buckets = {}
yearly_buckets = {}

processed_files = 0
total_rows = 0

print("=" * 70)
print("RISKVERSE AI - NUMERICAL DISTRIBUTION INVESTIGATION")
print("=" * 70)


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

        actual_columns = set(reader.fieldnames or [])

        required_columns = {
            "Program",
            "ApprovalFY",
        }

        missing_required = (
            required_columns - actual_columns
        )

        if missing_required:
            raise ValueError(
                f"{filename}: Missing columns "
                f"{sorted(missing_required)}"
            )

        possible_program = (
            "504" if "504" in filename else "7A"
        )

        for feature in FEATURES:

            if feature not in actual_columns:

                if (
                    possible_program,
                    feature,
                ) not in EXPECTED_NOT_APPLICABLE:

                    raise ValueError(
                        f"Unexpected absent feature: "
                        f"{possible_program} - {feature}"
                    )

        for row in reader:

            file_rows += 1

            program = (
                row.get("Program") or ""
            ).strip().upper()

            year_text = (
                row.get("ApprovalFY") or ""
            ).strip()

            if program not in {"7A", "504"}:
                raise ValueError(
                    f"Invalid Program: {program}"
                )

            try:
                year = int(year_text)

            except ValueError as exc:
                raise ValueError(
                    f"Invalid ApprovalFY: {year_text}"
                ) from exc

            for feature in FEATURES:

                if feature not in actual_columns:
                    continue

                overall_key = (
                    program,
                    feature,
                )

                yearly_key = (
                    program,
                    year,
                    feature,
                )

                if overall_key not in overall_buckets:

                    overall_buckets[overall_key] = new_bucket(
                        overall_key,
                        OVERALL_SAMPLE_SIZE,
                    )

                if yearly_key not in yearly_buckets:

                    yearly_buckets[yearly_key] = new_bucket(
                        yearly_key,
                        YEARLY_SAMPLE_SIZE,
                    )

                classification, value = parse_numeric(
                    row.get(feature)
                )

                update_bucket(
                    overall_buckets[overall_key],
                    classification,
                    value,
                    filename,
                    file_rows + 1,
                )

                update_bucket(
                    yearly_buckets[yearly_key],
                    classification,
                    value,
                    filename,
                    file_rows + 1,
                )

    processed_files += 1
    total_rows += file_rows

    print(f"Rows processed: {file_rows:,}")


# ============================================================
# REPORT 1: OVERALL DISTRIBUTION
# ============================================================

overall_report = (
    OUTPUT_DIR / "numeric_distribution_overall.csv"
)

overall_fields = [
    "Program",
    "Feature",
    "Applicability",
    "ZeroRecords",
    "NegativeRecords",
    "PositiveRecords",
    "SamplingMethod",
    "SamplingSeed",
]

stat_fields = [
    "TotalRecords",
    "ValidRecords",
    "MissingRecords",
    "InvalidRecords",
    "MeanFullData",
    "PopulationStdDevFullData",
    "MinFullData",
    "MaxFullData",
    "SkewnessFullData",
    "SampleSize",
    "P01Sample",
    "P05Sample",
    "P25Sample",
    "MedianSample",
    "P75Sample",
    "P90Sample",
    "P95Sample",
    "P99Sample",
    "IQRSample",
    "LowerIQRFenceSample",
    "UpperIQRFenceSample",
    "IQRFlagCountSample",
    "IQRFlagPctSample",
    "ExtremeFlagCountSample",
    "ExtremeFlagPctSample",
]

overall_rows = []

for program in ["504", "7A"]:

    for feature in FEATURES:

        key = (program, feature)

        if key not in overall_buckets:

            if key not in EXPECTED_NOT_APPLICABLE:
                raise RuntimeError(
                    f"Unexpected missing bucket: {key}"
                )

            overall_rows.append({
                "Program": program,
                "Feature": feature,
                "Applicability": "NOT APPLICABLE",
            })

            continue

        bucket = overall_buckets[key]

        stats = calculate_statistics(bucket)

        output = {
            "Program": program,
            "Feature": feature,
            "Applicability": "APPLICABLE",
            "ZeroRecords": bucket["zero"],
            "NegativeRecords": bucket["negative"],
            "PositiveRecords": bucket["positive"],
            "SamplingMethod": "Reservoir sampling",
            "SamplingSeed": RANDOM_SEED,
        }

        output.update(stats)

        overall_rows.append(output)

write_csv(
    overall_report,
    overall_fields + stat_fields,
    overall_rows,
)


# ============================================================
# REPORT 2: YEAR-WISE DISTRIBUTION
# ============================================================

yearly_report = (
    OUTPUT_DIR / "numeric_distribution_yearly.csv"
)

yearly_rows = []

for key in sorted(yearly_buckets):

    program, year, feature = key

    bucket = yearly_buckets[key]

    stats = calculate_statistics(bucket)

    output = {
        "Program": program,
        "ApprovalFY": year,
        "Feature": feature,
        "ZeroRecords": bucket["zero"],
        "NegativeRecords": bucket["negative"],
        "PositiveRecords": bucket["positive"],
        "SamplingMethod": "Reservoir sampling",
        "SamplingSeed": RANDOM_SEED,
    }

    output.update(stats)

    yearly_rows.append(output)

write_csv(
    yearly_report,
    [
        "Program",
        "ApprovalFY",
        "Feature",
        "ZeroRecords",
        "NegativeRecords",
        "PositiveRecords",
        "SamplingMethod",
        "SamplingSeed",
    ] + stat_fields,
    yearly_rows,
)


# ============================================================
# REPORT 3: EXACT EXTREME VALUE REVIEW
# ============================================================

extreme_report = (
    OUTPUT_DIR / "numeric_distribution_extremes.csv"
)

extreme_fields = [
    "Program",
    "Feature",
    "ExtremeType",
    "Rank",
    "Value",
    "SourceFile",
    "SourceRow",
    "ReviewStatus",
]

extreme_rows = []

for key in sorted(overall_buckets):

    program, feature = key

    bucket = overall_buckets[key]

    smallest = sorted(
        bucket["smallest"],
        key=lambda item: (-item[0], item[1], item[2]),
    )

    largest = sorted(
        bucket["largest"],
        key=lambda item: (-item[0], item[1], item[2]),
    )

    for rank, item in enumerate(smallest, start=1):

        negative_value, filename, source_row = item

        extreme_rows.append({
            "Program": program,
            "Feature": feature,
            "ExtremeType": "LOWEST",
            "Rank": rank,
            "Value": -negative_value,
            "SourceFile": filename,
            "SourceRow": source_row,
            "ReviewStatus": "REQUIRES_REVIEW",
        })

    for rank, item in enumerate(largest, start=1):

        value, filename, source_row = item

        extreme_rows.append({
            "Program": program,
            "Feature": feature,
            "ExtremeType": "HIGHEST",
            "Rank": rank,
            "Value": value,
            "SourceFile": filename,
            "SourceRow": source_row,
            "ReviewStatus": "REQUIRES_REVIEW",
        })

write_csv(
    extreme_report,
    extreme_fields,
    extreme_rows,
)


# ============================================================
# REPORT 4: PROCESSING SUMMARY
# ============================================================

summary_report = (
    OUTPUT_DIR / "numeric_distribution_processing_summary.csv"
)

summary_fields = [
    "Program",
    "Feature",
    "TotalRecords",
    "ValidRecords",
    "MissingRecords",
    "InvalidRecords",
    "ZeroRecords",
    "NegativeRecords",
    "PositiveRecords",
    "OverallSampleSize",
    "YearlySampleLimit",
    "ExtremeValuesRetainedPerSide",
    "SamplingMethod",
    "SamplingSeed",
]

summary_rows = []

for key in sorted(overall_buckets):

    program, feature = key

    bucket = overall_buckets[key]

    summary_rows.append({
        "Program": program,
        "Feature": feature,
        "TotalRecords": bucket["total"],
        "ValidRecords": bucket["valid"],
        "MissingRecords": bucket["missing"],
        "InvalidRecords": bucket["invalid"],
        "ZeroRecords": bucket["zero"],
        "NegativeRecords": bucket["negative"],
        "PositiveRecords": bucket["positive"],
        "OverallSampleSize": len(bucket["sample"]),
        "YearlySampleLimit": YEARLY_SAMPLE_SIZE,
        "ExtremeValuesRetainedPerSide": EXTREME_LIMIT,
        "SamplingMethod": "Reservoir sampling",
        "SamplingSeed": RANDOM_SEED,
    })

write_csv(
    summary_report,
    summary_fields,
    summary_rows,
)


# ============================================================
# RECONCILIATION
# ============================================================

reconciliation_passed = True

for key, bucket in overall_buckets.items():

    if (
        bucket["missing"]
        + bucket["invalid"]
        + bucket["valid"]
        != bucket["total"]
    ):
        reconciliation_passed = False

    if (
        bucket["zero"]
        + bucket["negative"]
        + bucket["positive"]
        != bucket["valid"]
    ):
        reconciliation_passed = False

    if len(bucket["sample"]) > bucket["valid"]:
        reconciliation_passed = False

# Yearly reconciliation against overall buckets.
for (program, feature), overall_bucket in overall_buckets.items():

    yearly_buckets_for_feature = [
        bucket
        for (year_program, year, year_feature), bucket
        in yearly_buckets.items()
        if year_program == program and year_feature == feature
    ]

    for field in [
        "total",
        "valid",
        "missing",
        "invalid",
        "zero",
        "negative",
        "positive",
    ]:

        yearly_total = sum(
            bucket[field]
            for bucket in yearly_buckets_for_feature
        )

        if yearly_total != overall_bucket[field]:
            reconciliation_passed = False

if not reconciliation_passed:
    raise RuntimeError(
        "Numerical distribution reconciliation failed."
    )


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("CORRECTED INVESTIGATION COMPLETED")
print("=" * 70)

print(f"Files processed: {processed_files}")
print(f"Total rows scanned: {total_rows:,}")
print(f"Numerical features investigated: {len(FEATURES)}")

print("\nStatistics methodology:")
print("- Mean: all valid records")
print("- Population standard deviation: all valid records")
print("- Minimum and maximum: all valid records")
print("- Skewness: all valid records using corrected online calculation")
print("- Percentiles: reproducible reservoir sample")
print("- IQR flags: reservoir sample only")
print("- Extreme values: exact values with source row references")

print("\nSampling configuration:")
print(f"Overall sample limit: {OVERALL_SAMPLE_SIZE:,}")
print(f"Yearly sample limit: {YEARLY_SAMPLE_SIZE:,}")
print(f"Random seed: {RANDOM_SEED}")
print(f"Extreme values per side: {EXTREME_LIMIT}")

print("\nGenerated reports:")
print(f"1. {overall_report}")
print(f"2. {yearly_report}")
print(f"3. {extreme_report}")
print(f"4. {summary_report}")

print("\nReconciliation:")
print(
    f"Numerical classification: "
    f"{'PASS' if reconciliation_passed else 'FAIL'}"
)

print("\nImportant:")
print("- No records were deleted.")
print("- No values were capped or transformed.")
print("- No imputation was performed.")
print("- IQR flags are investigation indicators, not invalidity decisions.")

print("\nAll processing completed successfully.")
print("=" * 70)
