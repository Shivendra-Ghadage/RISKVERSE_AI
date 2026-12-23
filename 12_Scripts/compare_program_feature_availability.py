
import csv
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
METADATA_DIR = PROJECT_ROOT / "02_Data" / "metadata"

HISTORICAL_REPORT = METADATA_DIR / "historical_feature_availability_report.csv"
MISSING_REPORT = METADATA_DIR / "missing_value_overall_report.csv"

OUTPUT_REPORT = METADATA_DIR / "program_feature_availability_comparison.csv"

PROGRAMS = {
    "7A": "FOIA_7a_",
    "504": "FOIA_504_",
}


def read_csv(path):
    if not path.exists():
        raise FileNotFoundError(f"Required report not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames, list(reader)


def get_program(dataset_name):
    for program, prefix in PROGRAMS.items():
        if dataset_name.startswith(prefix):
            return program
    return None


def main():
    historical_fields, historical_rows = read_csv(HISTORICAL_REPORT)
    missing_fields, missing_rows = read_csv(MISSING_REPORT)

    required_historical = {
        "dataset_name",
        "feature_name",
        "column_available",
    }

    required_missing = {
        "dataset_name",
        "feature_name",
        "total_records",
        "missing_count",
        "populated_count",
    }

    if not required_historical.issubset(set(historical_fields or [])):
        raise ValueError("Historical availability report has unexpected columns.")

    if not required_missing.issubset(set(missing_fields or [])):
        raise ValueError("Missing-value report has unexpected columns.")

    # Identify unique datasets and feature schema availability.
    schema_status = {}

    for row in historical_rows:
        dataset = row["dataset_name"]
        feature = row["feature_name"]
        program = get_program(dataset)

        if program is None:
            continue

        key = (program, dataset, feature)
        available = row["column_available"].strip().lower() == "true"

        if key in schema_status and schema_status[key] != available:
            raise ValueError(
                f"Inconsistent schema availability: {dataset}, {feature}"
            )

        schema_status[key] = available

    datasets_by_program = defaultdict(set)

    for program, dataset, feature in schema_status:
        datasets_by_program[program].add(dataset)

    # Aggregate missing-value counts without averaging percentages.
    missing_aggregates = defaultdict(
        lambda: {
            "applicable_records": 0,
            "missing_count": 0,
            "populated_count": 0,
            "dataset_count": 0,
        }
    )

    seen_missing_keys = set()

    for row in missing_rows:
        dataset = row["dataset_name"]
        feature = row["feature_name"]
        program = get_program(dataset)

        if program is None:
            continue

        key = (program, dataset, feature)

        if key in seen_missing_keys:
            raise ValueError(f"Duplicate missing-value record: {key}")

        seen_missing_keys.add(key)

        # Ignore fields not present in that dataset's schema.
        if schema_status.get(key) is not True:
            continue

        aggregate = missing_aggregates[(program, feature)]

        aggregate["applicable_records"] += int(row["total_records"])
        aggregate["missing_count"] += int(row["missing_count"])
        aggregate["populated_count"] += int(row["populated_count"])
        aggregate["dataset_count"] += 1

    all_features = sorted({
        feature for _, _, feature in schema_status
    })

    output_rows = []

    for program in ("7A", "504"):
        program_datasets = datasets_by_program[program]
        total_datasets = len(program_datasets)

        for feature in all_features:
            applicable_datasets = {
                dataset
                for dataset in program_datasets
                if schema_status.get((program, dataset, feature)) is True
            }

            applicable_count = len(applicable_datasets)
            aggregate = missing_aggregates[(program, feature)]

            if applicable_count == 0:
                schema_status_label = "NOT_APPLICABLE"
                applicable_records = 0
                populated_count = 0
                missing_count = 0
                missing_percentage = ""
                availability_status = "NOT_APPLICABLE"
            else:
                schema_status_label = (
                    "AVAILABLE_IN_ALL_DATASETS"
                    if applicable_count == total_datasets
                    else "AVAILABLE_IN_SOME_DATASETS"
                )

                applicable_records = aggregate["applicable_records"]
                populated_count = aggregate["populated_count"]
                missing_count = aggregate["missing_count"]

                if applicable_records == 0:
                    missing_percentage = ""
                    availability_status = "NO_RECORDS"
                else:
                    missing_percentage = round(
                        missing_count / applicable_records * 100, 4
                    )

                    if missing_count == 0:
                        availability_status = "FULLY_POPULATED"
                    elif populated_count == 0:
                        availability_status = "FULLY_MISSING"
                    else:
                        availability_status = "PARTIALLY_POPULATED"

                if aggregate["dataset_count"] != applicable_count:
                    raise ValueError(
                        f"Dataset coverage mismatch for {program}, {feature}: "
                        f"schema={applicable_count}, "
                        f"missing report={aggregate['dataset_count']}"
                    )

            output_rows.append({
                "program": program,
                "feature_name": feature,
                "total_program_datasets": total_datasets,
                "applicable_dataset_count": applicable_count,
                "schema_status": schema_status_label,
                "applicable_records": applicable_records,
                "populated_count": populated_count,
                "missing_count": missing_count,
                "missing_percentage": missing_percentage,
                "availability_status": availability_status,
            })

    fieldnames = list(output_rows[0].keys()) if output_rows else []

    with OUTPUT_REPORT.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    print("\n" + "=" * 65)
    print("RISKVERSE AI - PROGRAM FEATURE AVAILABILITY COMPARISON")
    print("=" * 65)

    print(f"Historical report records: {len(historical_rows):,}")
    print(f"Missing-value report records: {len(missing_rows):,}")
    print(f"Programs analysed: {len(PROGRAMS)}")
    print(f"Features compared: {len(all_features)}")
    print(f"Output records: {len(output_rows)}")

    print("\nPROGRAM SUMMARY")

    for program in ("7A", "504"):
        rows = [r for r in output_rows if r["program"] == program]
        applicable = sum(
            r["schema_status"] != "NOT_APPLICABLE" for r in rows
        )
        not_applicable = len(rows) - applicable

        print(f"\n{program}:")
        print(f"  Features analysed: {len(rows)}")
        print(f"  Applicable features: {applicable}")
        print(f"  Not applicable features: {not_applicable}")

    print("\nOUTPUT:")
    print(OUTPUT_REPORT)

    print("\nSTATUS: SUCCESS")


if __name__ == "__main__":
    main()
