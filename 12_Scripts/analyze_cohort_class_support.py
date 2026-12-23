
import csv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_cohort_maturity_report.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_cohort_class_support_report.csv"
)

SUMMARY_FILE = (
    PROJECT_ROOT
    / "02_Data"
    / "metadata"
    / "program_class_support_summary.csv"
)


def safe_int(value):
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return 0


def calculate_percentage(value, total):
    if total == 0:
        return 0.0
    return round((value / total) * 100, 4)


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input report not found: {INPUT_FILE}"
        )

    cohort_results = []
    program_summary = {}

    with INPUT_FILE.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "Program",
            "ApprovalFY",
            "TotalRecords",
            "CHGOFF",
            "PIF",
            "ResolvedOutcomes",
            "CandidateChargeOffRatePct"
        }

        missing_columns = required_columns - set(
            reader.fieldnames or []
        )

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {sorted(missing_columns)}"
            )

        for row in reader:
            program = row["Program"].strip()
            approval_fy = safe_int(row["ApprovalFY"])

            total_records = safe_int(row["TotalRecords"])
            chargeoffs = safe_int(row["CHGOFF"])
            paid_in_full = safe_int(row["PIF"])
            resolved = safe_int(row["ResolvedOutcomes"])

            if chargeoffs + paid_in_full != resolved:
                raise ValueError(
                    f"Outcome reconciliation failed: "
                    f"{program}, FY{approval_fy}"
                )

            if resolved > total_records:
                raise ValueError(
                    f"Resolved outcomes exceed total records: "
                    f"{program}, FY{approval_fy}"
                )

            chargeoff_pct = calculate_percentage(
                chargeoffs, resolved
            )

            pif_pct = calculate_percentage(
                paid_in_full, resolved
            )

            minority_count = min(
                chargeoffs, paid_in_full
            )

            if chargeoffs == 0 and paid_in_full == 0:
                support_status = "NO_RESOLVED_OUTCOMES"
            elif chargeoffs == 0:
                support_status = "NO_CHARGEOFF_CLASS"
            elif paid_in_full == 0:
                support_status = "NO_PIF_CLASS"
            else:
                support_status = "BOTH_CLASSES_PRESENT"

            cohort_results.append({
                "Program": program,
                "ApprovalFY": approval_fy,
                "TotalRecords": total_records,
                "CHGOFF": chargeoffs,
                "PIF": paid_in_full,
                "ResolvedOutcomes": resolved,
                "CHGOFFPctOfResolved": chargeoff_pct,
                "PIFPctOfResolved": pif_pct,
                "MinorityClassCount": minority_count,
                "ResolvedOutcomeCoveragePct": calculate_percentage(
                    resolved, total_records
                ),
                "ClassSupportStatus": support_status
            })

            if program not in program_summary:
                program_summary[program] = {
                    "TotalCohorts": 0,
                    "TotalRecords": 0,
                    "TotalCHGOFF": 0,
                    "TotalPIF": 0,
                    "TotalResolved": 0,
                    "BothClassesPresentCohorts": 0,
                    "NoCHGOFFCohorts": 0,
                    "NoPIFCohorts": 0,
                    "NoResolvedOutcomeCohorts": 0,
                    "MinimumMinorityClassCount": None
                }

            summary = program_summary[program]

            summary["TotalCohorts"] += 1
            summary["TotalRecords"] += total_records
            summary["TotalCHGOFF"] += chargeoffs
            summary["TotalPIF"] += paid_in_full
            summary["TotalResolved"] += resolved

            if support_status == "BOTH_CLASSES_PRESENT":
                summary["BothClassesPresentCohorts"] += 1
            elif support_status == "NO_CHARGEOFF_CLASS":
                summary["NoCHGOFFCohorts"] += 1
            elif support_status == "NO_PIF_CLASS":
                summary["NoPIFCohorts"] += 1
            else:
                summary["NoResolvedOutcomeCohorts"] += 1

            if resolved > 0:
                if (
                    summary["MinimumMinorityClassCount"] is None
                    or minority_count <
                    summary["MinimumMinorityClassCount"]
                ):
                    summary["MinimumMinorityClassCount"] = (
                        minority_count
                    )

    cohort_results.sort(
        key=lambda x: (x["Program"], x["ApprovalFY"])
    )

    cohort_fields = list(cohort_results[0].keys())

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=cohort_fields
        )
        writer.writeheader()
        writer.writerows(cohort_results)

    summary_fields = [
        "Program",
        "TotalCohorts",
        "TotalRecords",
        "TotalCHGOFF",
        "TotalPIF",
        "TotalResolved",
        "OverallCHGOFFPct",
        "BothClassesPresentCohorts",
        "NoCHGOFFCohorts",
        "NoPIFCohorts",
        "NoResolvedOutcomeCohorts",
        "MinimumMinorityClassCount"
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

        for program, summary in sorted(
            program_summary.items()
        ):
            writer.writerow({
                "Program": program,
                "TotalCohorts": summary["TotalCohorts"],
                "TotalRecords": summary["TotalRecords"],
                "TotalCHGOFF": summary["TotalCHGOFF"],
                "TotalPIF": summary["TotalPIF"],
                "TotalResolved": summary["TotalResolved"],
                "OverallCHGOFFPct": calculate_percentage(
                    summary["TotalCHGOFF"],
                    summary["TotalResolved"]
                ),
                "BothClassesPresentCohorts":
                    summary["BothClassesPresentCohorts"],
                "NoCHGOFFCohorts": summary["NoCHGOFFCohorts"],
                "NoPIFCohorts": summary["NoPIFCohorts"],
                "NoResolvedOutcomeCohorts":
                    summary["NoResolvedOutcomeCohorts"],
                "MinimumMinorityClassCount":
                    summary["MinimumMinorityClassCount"]
            })

    print("\nCOHORT CLASS SUPPORT ANALYSIS COMPLETED")
    print("-" * 55)

    print(f"Total cohorts analysed: {len(cohort_results)}")
    print(f"Output report: {OUTPUT_FILE}")
    print(f"Summary report: {SUMMARY_FILE}")

    for program, summary in sorted(program_summary.items()):
        print(f"\nProgram: {program}")
        print(f"Total cohorts: {summary['TotalCohorts']}")
        print(f"Total CHGOFF: {summary['TotalCHGOFF']:,}")
        print(f"Total PIF: {summary['TotalPIF']:,}")
        print(f"Both classes present: "
              f"{summary['BothClassesPresentCohorts']}")
        print(f"No CHGOFF class: {summary['NoCHGOFFCohorts']}")
        print(f"No PIF class: {summary['NoPIFCohorts']}")
        print(f"No resolved outcomes: "
              f"{summary['NoResolvedOutcomeCohorts']}")
        print(f"Minimum minority class count: "
              f"{summary['MinimumMinorityClassCount']}")

    print("\nReconciliation: PASSED")


if __name__ == "__main__":
    main()
