
import csv
import math
import random
import statistics
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

SAMPLE_SIZE = 20000
TOP_CATEGORIES = 30
RANDOM_SEED = 42

CATEGORICAL_FEATURES = [
    "BusinessAge",
    "ProcessingMethod",
    "NaicsCode",
]

NUMERIC_FEATURES = [
    "GrossApproval",
    "JobsSupported",
]


def identify_program(filename):
    if filename.startswith("FOIA_7a_"):
        return "7A"
    if filename.startswith("FOIA_504_"):
        return "504"
    return None


def clean_value(value):
    if value is None:
        return ""
    return value.strip()


def parse_number(value):
    value = clean_value(value)

    if not value:
        return None

    try:
        number = float(value.replace(",", "").replace("$", ""))

        if not math.isfinite(number):
            return None

        return number
    except ValueError:
        return None


class NumericAccumulator:
    def __init__(self, seed):
        self.total_records = 0
        self.valid_count = 0
        self.missing_count = 0
        self.invalid_count = 0
        self.zero_count = 0
        self.negative_count = 0
        self.minimum = None
        self.maximum = None
        self.mean = 0.0
        self.m2 = 0.0
        self.sample = []
        self.random = random.Random(seed)

    def add(self, raw_value):
        self.total_records += 1
        number = parse_number(raw_value)

        if number is None:
            if clean_value(raw_value):
                self.invalid_count += 1
            else:
                self.missing_count += 1
            return

        self.valid_count += 1

        if number == 0:
            self.zero_count += 1

        if number < 0:
            self.negative_count += 1

        if self.minimum is None or number < self.minimum:
            self.minimum = number

        if self.maximum is None or number > self.maximum:
            self.maximum = number

        # Welford's online mean and variance.
        delta = number - self.mean
        self.mean += delta / self.valid_count
        delta2 = number - self.mean
        self.m2 += delta * delta2

        # Deterministic reservoir sampling.
        if len(self.sample) < SAMPLE_SIZE:
            self.sample.append(number)
        else:
            position = self.random.randrange(self.valid_count)

            if position < SAMPLE_SIZE:
                self.sample[position] = number

    def result(self):
        sample = sorted(self.sample)

        def percentile(values, percentage):
            if not values:
                return None

            position = (len(values) - 1) * percentage / 100
            lower = int(position)
            upper = min(lower + 1, len(values) - 1)
            fraction = position - lower

            return (
                values[lower] * (1 - fraction)
                + values[upper] * fraction
            )

        std_dev = None

        if self.valid_count > 1:
            std_dev = math.sqrt(
                self.m2 / (self.valid_count - 1)
            )

        return {
            "total_records": self.total_records,
            "valid_count": self.valid_count,
            "missing_count": self.missing_count,
            "invalid_count": self.invalid_count,
            "zero_count": self.zero_count,
            "negative_count": self.negative_count,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "mean": self.mean if self.valid_count else None,
            "standard_deviation": std_dev,
            "sample_size": len(sample),
            "sample_median": percentile(sample, 50),
            "sample_p25": percentile(sample, 25),
            "sample_p75": percentile(sample, 75),
            "sample_p90": percentile(sample, 90),
            "sample_p95": percentile(sample, 95),
            "sample_p99": percentile(sample, 99),
        }


def write_report(path, rows):
    if not rows:
        raise ValueError(f"No report records generated: {path}")

    with path.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not DATA_DIR.exists():
        raise FileNotFoundError(DATA_DIR)

    source_files = sorted(DATA_DIR.glob("FOIA_*.csv"))

    if len(source_files) != 6:
        raise ValueError(
            f"Expected 6 SBA CSV files, found {len(source_files)}"
        )

    category_counts = {
        (program, feature): Counter()
        for program in ("7A", "504")
        for feature in CATEGORICAL_FEATURES
    }

    category_totals = Counter()

    numeric_accumulators = {
        (program, feature): NumericAccumulator(
            RANDOM_SEED + index
        )
        for index, (program, feature) in enumerate(
            (p, f)
            for p in ("7A", "504")
            for f in NUMERIC_FEATURES
        )
    }

    file_results = []
    processed_total = 0

    for source_file in source_files:
        program = identify_program(source_file.name)

        if program is None:
            continue

        print(f"\nProcessing: {source_file.name}")

        file_rows = 0

        with source_file.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            required = set(
                CATEGORICAL_FEATURES + NUMERIC_FEATURES
            )

            if not required.issubset(set(reader.fieldnames or [])):
                raise ValueError(
                    f"Required features missing in {source_file.name}"
                )

            for row in reader:
                file_rows += 1
                processed_total += 1

                for feature in CATEGORICAL_FEATURES:
                    value = clean_value(row.get(feature))

                    if not value:
                        value = "MISSING"

                    category_counts[(program, feature)][value] += 1
                    category_totals[(program, feature)] += 1

                for feature in NUMERIC_FEATURES:
                    numeric_accumulators[
                        (program, feature)
                    ].add(row.get(feature))

        file_results.append({
            "dataset_name": source_file.name,
            "program": program,
            "records_processed": file_rows,
        })

        print(f"Records processed: {file_rows:,}")

    # Build categorical distribution report.
    categorical_rows = []

    for program in ("7A", "504"):
        for feature in CATEGORICAL_FEATURES:
            counts = category_counts[(program, feature)]
            total = category_totals[(program, feature)]

            for category, count in counts.most_common(TOP_CATEGORIES):
                categorical_rows.append({
                    "program": program,
                    "feature_name": feature,
                    "category": category,
                    "record_count": count,
                    "percentage": round(count / total * 100, 4),
                    "total_records": total,
                    "distinct_categories": len(counts),
                    "report_scope": (
                        "TOP_CATEGORIES"
                        if len(counts) > TOP_CATEGORIES
                        else "ALL_CATEGORIES"
                    ),
                })

    # Build numeric distribution report.
    numeric_rows = []

    for program in ("7A", "504"):
        for feature in NUMERIC_FEATURES:
            result = numeric_accumulators[
                (program, feature)
            ].result()

            numeric_rows.append({
                "program": program,
                "feature_name": feature,
                **result,
            })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    categorical_path = (
        OUTPUT_DIR / "program_categorical_distributions.csv"
    )

    numeric_path = (
        OUTPUT_DIR / "program_numeric_distributions.csv"
    )

    file_summary_path = (
        OUTPUT_DIR / "program_distribution_processing_summary.csv"
    )

    write_report(categorical_path, categorical_rows)
    write_report(numeric_path, numeric_rows)
    write_report(file_summary_path, file_results)

    print("\n" + "=" * 65)
    print("RISKVERSE AI - FEATURE DISTRIBUTION ANALYSIS")
    print("=" * 65)

    print(f"Source files processed: {len(file_results)}")
    print(f"Total records processed: {processed_total:,}")
    print(f"Categorical report records: {len(categorical_rows)}")
    print(f"Numeric report records: {len(numeric_rows)}")

    print("\nOUTPUT FILES:")
    print(categorical_path)
    print(numeric_path)
    print(file_summary_path)

    print("\nSTATUS: SUCCESS")


if __name__ == "__main__":
    main()
