
import csv
import heapq
import math
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "02_Data" / "01_Original" / "credit_risk"
OUTPUT_DIR = PROJECT_ROOT / "02_Data" / "metadata"

OUTPUT_FILE = OUTPUT_DIR / "numeric_distribution_anomaly_records.csv"

TOP_EXTREME_RECORDS = 20
FILE_OPEN_RETRIES = 3


def identify_program(filename):
    if filename.startswith("FOIA_7a_"):
        return "7A"
    if filename.startswith("FOIA_504_"):
        return "504"
    return "UNKNOWN"


def parse_number(value):
    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    try:
        number = float(value.replace(",", "").replace("$", ""))

        if not math.isfinite(number):
            return None

        return number

    except ValueError:
        return None


def open_source_file(path):
    for attempt in range(1, FILE_OPEN_RETRIES + 1):
        try:
            return path.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            )
        except PermissionError:
            if attempt == FILE_OPEN_RETRIES:
                raise

            print(
                f"Temporary access issue. "
                f"Retrying {attempt}/{FILE_OPEN_RETRIES - 1}..."
            )
            time.sleep(2)


def main():
    source_files = sorted(DATA_DIR.glob("FOIA_*.csv"))

    if len(source_files) != 6:
        raise ValueError(
            f"Expected 6 source files, found {len(source_files)}"
        )

    anomaly_records = []

    # Separate efficient heaps for each program.
    extreme_jobs = {
        "7A": [],
        "504": [],
    }

    sequence = 0
    processed_records = 0

    for source_file in source_files:
        program = identify_program(source_file.name)

        if program == "UNKNOWN":
            continue

        print(f"\nScanning: {source_file.name}")

        counts = {
            "gross_approval_zero": 0,
            "gross_approval_negative": 0,
            "gross_approval_missing": 0,
            "gross_approval_invalid": 0,
            "jobs_supported_missing": 0,
            "jobs_supported_invalid": 0,
            "jobs_supported_negative": 0,
        }

        file_rows = 0

        with open_source_file(source_file) as file:
            reader = csv.DictReader(file)

            required = {"GrossApproval", "JobsSupported"}

            if not required.issubset(set(reader.fieldnames or [])):
                raise ValueError(
                    f"Required fields missing: {source_file.name}"
                )

            for row_number, row in enumerate(reader, start=2):
                file_rows += 1
                processed_records += 1
                sequence += 1

                gross_raw = row.get("GrossApproval", "")
                jobs_raw = row.get("JobsSupported", "")

                gross = parse_number(gross_raw)
                jobs = parse_number(jobs_raw)

                base = {
                    "dataset_name": source_file.name,
                    "program": program,
                    "source_row_number": row_number,
                    "ApprovalFY": row.get("ApprovalFY", ""),
                    "ApprovalDate": row.get("ApprovalDate", ""),
                    "LoanStatus": row.get("LoanStatus", ""),
                    "GrossApproval": gross_raw,
                    "JobsSupported": jobs_raw,
                    "BusinessAge": row.get("BusinessAge", ""),
                    "ProcessingMethod": row.get("ProcessingMethod", ""),
                    "NaicsCode": row.get("NaicsCode", ""),
                }

                if gross is None:
                    if gross_raw.strip():
                        counts["gross_approval_invalid"] += 1
                        anomaly_type = "GROSS_APPROVAL_INVALID"
                    else:
                        counts["gross_approval_missing"] += 1
                        anomaly_type = "GROSS_APPROVAL_MISSING"

                    anomaly_records.append({
                        **base,
                        "anomaly_type": anomaly_type,
                    })

                elif gross == 0:
                    counts["gross_approval_zero"] += 1

                    anomaly_records.append({
                        **base,
                        "anomaly_type": "GROSS_APPROVAL_ZERO",
                    })

                elif gross < 0:
                    counts["gross_approval_negative"] += 1

                    anomaly_records.append({
                        **base,
                        "anomaly_type": "GROSS_APPROVAL_NEGATIVE",
                    })

                if jobs is None:
                    if jobs_raw.strip():
                        counts["jobs_supported_invalid"] += 1
                    else:
                        counts["jobs_supported_missing"] += 1

                elif jobs < 0:
                    counts["jobs_supported_negative"] += 1

                    anomaly_records.append({
                        **base,
                        "anomaly_type": "JOBS_SUPPORTED_NEGATIVE",
                    })

                elif jobs > 0:
                    heap = extreme_jobs[program]

                    entry = (jobs, sequence, base)

                    if len(heap) < TOP_EXTREME_RECORDS:
                        heapq.heappush(heap, entry)

                    elif jobs > heap[0][0]:
                        heapq.heapreplace(heap, entry)

        print(f"Rows processed: {file_rows:,}")

        for name, count in counts.items():
            if count:
                print(f"{name}: {count}")

    output_rows = list(anomaly_records)

    for program, heap in extreme_jobs.items():
        for jobs, sequence_number, base in sorted(
            heap,
            key=lambda item: item[0],
            reverse=True,
        ):
            output_rows.append({
                **base,
                "anomaly_type": "TOP_JOBS_SUPPORTED_VALUE",
            })

    fields = [
        "dataset_name",
        "program",
        "source_row_number",
        "ApprovalFY",
        "ApprovalDate",
        "LoanStatus",
        "GrossApproval",
        "JobsSupported",
        "BusinessAge",
        "ProcessingMethod",
        "NaicsCode",
        "anomaly_type",
    ]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_rows)

    print("\n" + "=" * 65)
    print("NUMERIC ANOMALY INVESTIGATION")
    print("=" * 65)

    print(f"Total records scanned: {processed_records:,}")
    print(f"GrossApproval / Jobs anomalies: {len(anomaly_records)}")

    for program, heap in extreme_jobs.items():
        print(
            f"Top JobsSupported records for {program}: {len(heap)}"
        )

    print("\nOUTPUT:")
    print(OUTPUT_FILE)

    print("\nSTATUS: SUCCESS")


if __name__ == "__main__":
    main()
