
import csv
from pathlib import Path
from collections import Counter, defaultdict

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

POSITIVE_STATUS = "CHGOFF"
NEGATIVE_STATUS = "PIF"


def normalize_status(value):
    value = (value or "").strip().upper()
    return "".join(value.split())


def get_program(filename):
    if "504" in filename:
        return "504"
    return "7A"


def analyze_file(file_path):
    counts = Counter()
    total_rows = 0

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            total_rows += 1

            status = normalize_status(
                row.get("LoanStatus", "")
            )

            counts[status or "BLANK"] += 1

    return total_rows, counts


def calculate_metrics(program, dataset, total_rows, counts):
    charge_off = counts.get("CHGOFF", 0)
    paid_in_full = counts.get("PIF", 0)

    eligible = charge_off + paid_in_full
    excluded = total_rows - eligible

    charge_off_rate = (
        charge_off / eligible * 100
        if eligible else 0
    )

    return {
        "Program": program,
        "Dataset": dataset,
        "TotalRecords": total_rows,
        "CHGOFF": charge_off,
        "PIF": paid_in_full,
        "CandidateEligibleRecords": eligible,
        "ExcludedRecords": excluded,
        "CandidateChargeOffRatePct": round(
            charge_off_rate, 4
        ),
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    dataset_results = []
    program_totals = defaultdict(Counter)

    print("=" * 70)
    print("RISKVERSE AI - DQ-006")
    print("7(a) vs 504 Modeling Strategy Investigation")
    print("=" * 70)

    for filename in SOURCE_FILES:
        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Source file not found: {file_path}"
            )

        print(f"\nAnalyzing: {filename}")

        total_rows, counts = analyze_file(file_path)

        program = get_program(filename)

        result = calculate_metrics(
            program,
            filename,
            total_rows,
            counts
        )

        dataset_results.append(result)

        program_totals[program]["TotalRecords"] += total_rows
        program_totals[program]["CHGOFF"] += counts.get(
            "CHGOFF", 0
        )
        program_totals[program]["PIF"] += counts.get(
            "PIF", 0
        )

        print(f"Total records : {total_rows:,}")
        print(f"CHGOFF        : {counts.get('CHGOFF', 0):,}")
        print(f"PIF           : {counts.get('PIF', 0):,}")
        print(
            "Candidate rate: "
            f"{result['CandidateChargeOffRatePct']:.4f}%"
        )

    program_results = []

    for program, counts in sorted(program_totals.items()):
        total = counts["TotalRecords"]
        charge_off = counts["CHGOFF"]
        paid_in_full = counts["PIF"]

        eligible = charge_off + paid_in_full

        rate = (
            charge_off / eligible * 100
            if eligible else 0
        )

        program_results.append({
            "Program": program,
            "TotalRecords": total,
            "CHGOFF": charge_off,
            "PIF": paid_in_full,
            "CandidateEligibleRecords": eligible,
            "ExcludedRecords": total - eligible,
            "CandidateChargeOffRatePct": round(rate, 4),
        })

    dataset_report = (
        OUTPUT_DIR / "program_modeling_dataset_report.csv"
    )

    program_report = (
        OUTPUT_DIR / "program_modeling_comparison_report.csv"
    )

    with dataset_report.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(dataset_results[0].keys())
        )
        writer.writeheader()
        writer.writerows(dataset_results)

    with program_report.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(program_results[0].keys())
        )
        writer.writeheader()
        writer.writerows(program_results)

    print("\n" + "=" * 70)
    print("PROGRAM-WISE COMPARISON")
    print("=" * 70)

    for result in program_results:
        print(f"\nProgram: {result['Program']}")
        for key, value in result.items():
            if key != "Program":
                print(f"{key}: {value:,}" if isinstance(
                    value, int
                ) else f"{key}: {value}")

    print("\nReports generated successfully:")
    print(dataset_report)
    print(program_report)


if __name__ == "__main__":
    main()
