
import csv
import statistics
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_yearly_outcomes_report.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_temporal_stability_report.csv"
)

SUMMARY_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_temporal_stability_summary.csv"
)


def to_int(value):
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def to_float(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def calculate_rate(chargeoffs, pif):
    resolved = chargeoffs + pif

    if resolved == 0:
        return None

    return (chargeoffs / resolved) * 100


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    program_data = {}

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required = {
            "Program",
            "ApprovalFY",
            "TotalRecords",
            "CHGOFF",
            "PIF",
            "CandidateEligibleRecords",
            "ExcludedRecords",
            "CandidateChargeOffRatePct"
        }

        missing = required - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        for row in reader:
            program = row["Program"].strip()
            year = to_int(row["ApprovalFY"])

            total = to_int(row["TotalRecords"])
            chargeoffs = to_int(row["CHGOFF"])
            pif = to_int(row["PIF"])
            eligible = to_int(row["CandidateEligibleRecords"])
            excluded = to_int(row["ExcludedRecords"])

            if chargeoffs + pif != eligible:
                raise ValueError(
                    f"Eligible reconciliation failed: {program}, FY{year}"
                )

            if eligible + excluded != total:
                raise ValueError(
                    f"Total reconciliation failed: {program}, FY{year}"
                )

            rate = calculate_rate(chargeoffs, pif)

            program_data.setdefault(program, []).append({
                "Program": program,
                "ApprovalFY": year,
                "TotalRecords": total,
                "CHGOFF": chargeoffs,
                "PIF": pif,
                "CandidateEligibleRecords": eligible,
                "ExcludedRecords": excluded,
                "CandidateChargeOffRatePct": (
                    round(rate, 4) if rate is not None else None
                )
            })

    detailed_results = []
    summary_results = []

    for program, records in sorted(program_data.items()):
        records.sort(key=lambda x: x["ApprovalFY"])

        valid_rates = []

        for index, record in enumerate(records):
            rate = record["CandidateChargeOffRatePct"]

            previous_rate = (
                records[index - 1]["CandidateChargeOffRatePct"]
                if index > 0 else None
            )

            if rate is not None:
                valid_rates.append(rate)

            if rate is None or previous_rate is None:
                year_change = None
            else:
                year_change = round(rate - previous_rate, 4)

            rolling_rates = [
                item["CandidateChargeOffRatePct"]
                for item in records[max(0, index - 4):index + 1]
                if item["CandidateChargeOffRatePct"] is not None
            ]

            rolling_average = (
                round(statistics.mean(rolling_rates), 4)
                if rolling_rates else None
            )

            detailed_results.append({
                **record,
                "PreviousYearChargeOffRatePct": previous_rate,
                "YearOverYearChangePercentagePoints": year_change,
                "Rolling5CohortAveragePct": rolling_average
            })

        changes = [
            detailed_results[-len(records) + i][
                "YearOverYearChangePercentagePoints"
            ]
            for i in range(len(records))
        ]

        changes = [value for value in changes if value is not None]

        summary_results.append({
            "Program": program,
            "TotalCohorts": len(records),
            "CohortsWithResolvedOutcomes": len(valid_rates),
            "MinimumObservedRatePct": (
                round(min(valid_rates), 4) if valid_rates else None
            ),
            "MaximumObservedRatePct": (
                round(max(valid_rates), 4) if valid_rates else None
            ),
            "MeanCohortRatePct": (
                round(statistics.mean(valid_rates), 4)
                if valid_rates else None
            ),
            "MedianCohortRatePct": (
                round(statistics.median(valid_rates), 4)
                if valid_rates else None
            ),
            "StdDevCohortRatePct": (
                round(statistics.stdev(valid_rates), 4)
                if len(valid_rates) > 1 else None
            ),
            "MeanAbsoluteYearlyChangePP": (
                round(
                    statistics.mean(abs(value) for value in changes),
                    4
                )
                if changes else None
            )
        })

    detailed_fields = list(detailed_results[0].keys())
    summary_fields = list(summary_results[0].keys())

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=detailed_fields
        )
        writer.writeheader()
        writer.writerows(detailed_results)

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
        writer.writerows(summary_results)

    print("\nTEMPORAL STABILITY ANALYSIS COMPLETED")
    print("-" * 55)
    print(f"Programs analysed: {len(program_data)}")
    print(f"Total cohorts: {len(detailed_results)}")
    print(f"Detailed report: {OUTPUT_FILE}")
    print(f"Summary report: {SUMMARY_FILE}")

    for summary in summary_results:
        print(f"\nProgram: {summary['Program']}")
        print(
            f"Mean cohort rate: "
            f"{summary['MeanCohortRatePct']}%"
        )
        print(
            f"Median cohort rate: "
            f"{summary['MedianCohortRatePct']}%"
        )
        print(
            f"Minimum rate: "
            f"{summary['MinimumObservedRatePct']}%"
        )
        print(
            f"Maximum rate: "
            f"{summary['MaximumObservedRatePct']}%"
        )
        print(
            f"Mean absolute yearly change: "
            f"{summary['MeanAbsoluteYearlyChangePP']} percentage points"
        )

    print("\nReconciliation: PASSED")


if __name__ == "__main__":
    main()
