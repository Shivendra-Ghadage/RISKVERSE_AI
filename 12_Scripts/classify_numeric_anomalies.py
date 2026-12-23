import csv
from pathlib import Path

import pandas as pd


# ============================================================
# RISKVERSE AI
# Numeric Anomaly Classification
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
METADATA_DIR = PROJECT_ROOT / "02_Data" / "metadata"

INPUT_FILE = METADATA_DIR / "numeric_extreme_context_report.csv"
OUTPUT_FILE = METADATA_DIR / "numeric_anomaly_classification_report.csv"

REQUIRED_COLUMNS = [
    "Program",
    "Feature",
    "ExtremeType",
    "Rank",
    "ExtremeValue",
    "SourceValue",
    "SourceFile",
    "SourceRow",
    "ProgramMatch",
    "ValueMatch",
    "VerificationStatus",
    "ApprovalFY",
    "LoanStatus",
    "GrossApproval",
    "SBAGuaranteedApproval",
    "ThirdPartyDollars",
    "JobsSupported",
    "TermInMonths",
    "InitialInterestRate",
]


def is_true(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def classify_record(row):
    feature = str(row["Feature"]).strip()
    value = pd.to_numeric(row["SourceValue"], errors="coerce")
    extreme_type = str(row["ExtremeType"]).strip().upper()

    result = {
        "AnomalyCategory": "EXTREME_VALUE_REVIEW",
        "Priority": "LOW",
        "RecommendedTreatment": "Preserve original value; review in feature context.",
        "DecisionStatus": "PENDING_MODELING_VALIDATION",
        "Reason": "Retained as an exact extreme observation; extremeness alone does not prove invalidity.",
    }

    if pd.isna(value):
        result.update({
            "AnomalyCategory": "UNAVAILABLE_SOURCE_VALUE",
            "Priority": "HIGH",
            "RecommendedTreatment": "Do not use this record for numeric classification until source value is verified.",
            "DecisionStatus": "HOLD_FOR_REVIEW",
            "Reason": "The verified source value is not numeric or is unavailable.",
        })
        return result

    if feature == "GrossApproval":
        if value < 0:
            result.update({
                "AnomalyCategory": "NEGATIVE_LOAN_APPROVAL",
                "Priority": "CRITICAL",
                "RecommendedTreatment": "Preserve source value; flag as invalid amount candidate and exclude from amount-dependent calculations until reviewed.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "A negative approved loan amount requires source/business validation.",
            })
        elif value == 0:
            result.update({
                "AnomalyCategory": "ZERO_LOAN_APPROVAL",
                "Priority": "HIGH",
                "RecommendedTreatment": "Preserve source value; flag and assess eligibility for amount-dependent analysis.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "A zero approval amount may not represent a usable positive loan amount.",
            })
        elif extreme_type == "HIGHEST":
            result.update({
                "AnomalyCategory": "HIGH_APPROVAL_AMOUNT",
                "Priority": "MEDIUM",
                "RecommendedTreatment": "Preserve; verify program-specific meaning and assess scaling only within the relevant program.",
                "DecisionStatus": "PENDING_MODELING_VALIDATION",
                "Reason": "High approval values may be legitimate and 7(a)/504 GrossApproval meanings differ.",
            })

    elif feature == "SBAGuaranteedApproval":
        if value < 0:
            result.update({
                "AnomalyCategory": "NEGATIVE_SBA_GUARANTEE",
                "Priority": "CRITICAL",
                "RecommendedTreatment": "Preserve source value; flag as invalid amount candidate and exclude from amount-dependent calculations until reviewed.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "A negative SBA guaranteed approval amount requires source/business validation.",
            })
        elif value == 0:
            result.update({
                "AnomalyCategory": "ZERO_SBA_GUARANTEE",
                "Priority": "HIGH",
                "RecommendedTreatment": "Preserve source value; verify business meaning before use in guarantee-related ratios or features.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "A zero guarantee amount may be valid in some contexts but requires review.",
            })
        elif extreme_type == "HIGHEST":
            result.update({
                "AnomalyCategory": "HIGH_SBA_GUARANTEE",
                "Priority": "MEDIUM",
                "RecommendedTreatment": "Preserve; assess within 7(a) program context.",
                "DecisionStatus": "PENDING_MODELING_VALIDATION",
                "Reason": "High values are not automatically invalid.",
            })

    elif feature == "TermInMonths":
        if value == 0:
            result.update({
                "AnomalyCategory": "ZERO_LOAN_TERM",
                "Priority": "HIGH",
                "RecommendedTreatment": "Preserve and create a quality flag; do not replace with an assumed term.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "Zero term requires review; revolving status alone does not explain all observed zero-term records.",
            })
        elif value > 360:
            result.update({
                "AnomalyCategory": "LONG_LOAN_TERM",
                "Priority": "HIGH",
                "RecommendedTreatment": "Preserve and flag for contextual review; do not apply an arbitrary cap.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "Observed term exceeds 360 months; source/business context is required before judging validity.",
            })

    elif feature == "InitialInterestRate":
        if value == 0:
            result.update({
                "AnomalyCategory": "ZERO_INITIAL_INTEREST_RATE",
                "Priority": "MEDIUM",
                "RecommendedTreatment": "Preserve; investigate historical and program context; do not replace automatically.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "Zero rate may reflect source or historical circumstances and is not automatically invalid.",
            })
        elif value > 20:
            result.update({
                "AnomalyCategory": "HIGH_INITIAL_INTEREST_RATE",
                "Priority": "HIGH",
                "RecommendedTreatment": "Preserve; verify rate definition and historical context before modeling.",
                "DecisionStatus": "FLAG_FOR_REVIEW",
                "Reason": "Observed rate above 20% requires contextual review; high value alone does not prove an error.",
            })

    elif feature == "JobsSupported":
        if value == 0:
            result.update({
                "AnomalyCategory": "ZERO_JOBS_SUPPORTED",
                "Priority": "LOW",
                "RecommendedTreatment": "Preserve as a valid reported zero; keep distinct from missing values.",
                "DecisionStatus": "PRESERVE",
                "Reason": "Zero is observed in the source and is not automatically missing or invalid.",
            })
        elif extreme_type == "HIGHEST":
            result.update({
                "AnomalyCategory": "HIGH_JOBS_SUPPORTED",
                "Priority": "LOW",
                "RecommendedTreatment": "Preserve; do not cap or delete solely because the value is large.",
                "DecisionStatus": "PRESERVE",
                "Reason": "JobsSupported is lender-reported and not audited or validated by SBA.",
            })

    elif feature == "ThirdPartyDollars":
        if value == 0:
            result.update({
                "AnomalyCategory": "ZERO_THIRD_PARTY_FINANCING",
                "Priority": "LOW",
                "RecommendedTreatment": "Preserve; keep zero distinct from missing and assess in 504 financing context.",
                "DecisionStatus": "PRESERVE",
                "Reason": "Zero third-party financing is not automatically an error.",
            })
        elif extreme_type == "HIGHEST":
            result.update({
                "AnomalyCategory": "HIGH_THIRD_PARTY_FINANCING",
                "Priority": "LOW",
                "RecommendedTreatment": "Preserve; interpret separately from GrossApproval because the fields represent different financing components.",
                "DecisionStatus": "PRESERVE",
                "Reason": "Large third-party financing amounts are not inherently inconsistent with the SBA/CDC amount.",
            })

    return result


def main():
    print("=" * 70)
    print("RISKVERSE AI - NUMERIC ANOMALY CLASSIFICATION")
    print("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input report not found: {INPUT_FILE}\n"
            "Place numeric_extreme_context_report.csv in 02_Data/metadata."
        )

    df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing_columns:
        raise ValueError(f"Input report is missing columns: {missing_columns}")

    print(f"Input records loaded: {len(df):,}")

    verification_ok = (
        df["ProgramMatch"].map(is_true)
        & df["ValueMatch"].map(is_true)
        & df["VerificationStatus"].astype(str).str.strip().str.upper().eq("VERIFIED")
    )

    if not verification_ok.all():
        failed = int((~verification_ok).sum())
        raise ValueError(
            f"Source verification failed for {failed} records. "
            "Classification stopped; investigate source references first."
        )

    classifications = df.apply(classify_record, axis=1, result_type="expand")
    output = pd.concat([df, classifications], axis=1)

    # Keep the source report's original order and values.
    output.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
        quoting=csv.QUOTE_MINIMAL,
    )

    print(f"Verified references: {len(df):,}")
    print(f"Classified records: {len(output):,}")
    print(f"Output: {OUTPUT_FILE}")

    print("\nDecision status counts:")
    for status, count in output["DecisionStatus"].value_counts().items():
        print(f"- {status}: {count:,}")

    print("\nPriority counts:")
    for priority, count in output["Priority"].value_counts().items():
        print(f"- {priority}: {count:,}")

    print("\nFeature classification counts:")
    summary = (
        output.groupby(["Feature", "AnomalyCategory"], dropna=False)
        .size()
        .reset_index(name="Records")
    )
    for _, item in summary.iterrows():
        print(
            f"- {item['Feature']} | {item['AnomalyCategory']}: "
            f"{item['Records']:,}"
        )

    print("\nValidation:")
    print(f"- All source references verified: {'PASS' if verification_ok.all() else 'FAIL'}")
    print(f"- Output row count preserved: {'PASS' if len(output) == len(df) else 'FAIL'}")
    print("- Original source datasets modified: NO")
    print("- Automatic value correction or deletion: NO")

    if len(output) != len(df):
        raise RuntimeError("Output row count validation failed.")

    print("\nNumeric anomaly classification completed successfully.")
    print("=" * 70)


if __name__ == "__main__":
    main()
