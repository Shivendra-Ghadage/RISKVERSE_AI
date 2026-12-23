
import csv
from collections import defaultdict
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

OUTPUT_FILE = (
    OUTPUT_DIR / "outcome_feature_relationships_report.csv"
)

SUMMARY_FILE = (
    OUTPUT_DIR / "outcome_feature_relationships_summary.csv"
)

FEATURES = [
    "BusinessAge",
    "BusinessType",
    "ProcessingMethod",
    "NaicsCode",
    "CollateralInd"
]

EXPECTED_PROGRAMS = {"7A", "504"}


def normalize_status(value):
    value = (value or "").strip().upper()
    value = "".join(value.split())

    if value == "PIF":
        return "PIF"

    if value == "CHGOFF":
        return "CHGOFF"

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

    # Key: (Program, Feature, Category)
    counts = defaultdict(lambda: {
        "CHGOFF": 0,
        "PIF": 0
    })

    processing_summary = defaultdict(lambda: {
        "TotalRows": 0,
        "CHGOFF": 0,
        "PIF": 0,
        "ExcludedRows": 0
    })

    processed_files = 0
    total_rows = 0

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
                "LoanStatus",
                *FEATURES
            }

            missing = required_columns - set(
                reader.fieldnames or []
            )

            if missing:
                raise ValueError(
                    f"{file_path.name}: Missing columns "
                    f"{sorted(missing)}"
                )

            file_rows = 0

            for row in reader:
                file_rows += 1
                total_rows += 1

                program = (row.get("Program") or "").strip().upper()

                if program not in EXPECTED_PROGRAMS:
                    raise ValueError(
                        f"Unexpected program {program} "
                        f"in {file_path.name}"
                    )

                processing_summary[program]["TotalRows"] += 1

                status = normalize_status(row.get("LoanStatus"))

                if status is None:
                    processing_summary[program]["ExcludedRows"] += 1
                    continue

                processing_summary[program][status] += 1

                for feature in FEATURES:
                    category = normalize_category(
                        row.get(feature)
                    )

                    key = (program, feature, category)
                    counts[key][status] += 1

            print(f"Rows processed: {file_rows:,}")

        processed_files += 1

    report_rows = []

    for (program, feature, category), values in sorted(
        counts.items()
    ):
        chargeoffs = values["CHGOFF"]
        pif = values["PIF"]
        resolved = chargeoffs + pif

        rate = (
            round((chargeoffs / resolved) * 100, 4)
            if resolved else None
        )

        report_rows.append({
            "Program": program,
            "Feature": feature,
            "Category": category,
            "CHGOFF": chargeoffs,
            "PIF": pif,
            "ResolvedRecords": resolved,
            "ObservedCHGOFFPct": rate
        })

    report_fields = [
        "Program",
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

    summary_rows = []

    for program in sorted(EXPECTED_PROGRAMS):
        values = processing_summary[program]

        summary_rows.append({
            "Program": program,
            "TotalRowsScanned": values["TotalRows"],
            "CHGOFFRecords": values["CHGOFF"],
            "PIFRecords": values["PIF"],
            "ResolvedRecords": (
                values["CHGOFF"] + values["PIF"]
            ),
            "ExcludedRecords": values["ExcludedRows"]
        })

    summary_fields = [
        "Program",
        "TotalRowsScanned",
        "CHGOFFRecords",
        "PIFRecords",
        "ResolvedRecords",
        "ExcludedRecords"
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

    print("\n" + "=" * 60)
    print("OUTCOME FEATURE RELATIONSHIP ANALYSIS COMPLETED")
    print("=" * 60)

    print(f"Files processed: {processed_files}")
    print(f"Total source rows scanned: {total_rows:,}")
    print(f"Feature categories analysed: {len(report_rows):,}")

    for row in summary_rows:
        print(f"\nProgram: {row['Program']}")
        print(f"Total records: {row['TotalRowsScanned']:,}")
        print(f"CHGOFF: {row['CHGOFFRecords']:,}")
        print(f"PIF: {row['PIFRecords']:,}")
        print(f"Resolved: {row['ResolvedRecords']:,}")
        print(f"Excluded: {row['ExcludedRecords']:,}")

    print(f"\nDetailed report: {OUTPUT_FILE}")
    print(f"Summary report: {SUMMARY_FILE}")

    print("\nSource scan completed successfully.")


if __name__ == "__main__":
    main()
