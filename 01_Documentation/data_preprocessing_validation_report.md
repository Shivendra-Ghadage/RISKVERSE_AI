# RISKVERSE AI – Data Preprocessing Validation Report

## 1. Overview

The RISKVERSE AI Data Preprocessing Engine transforms the original SBA 7(a) and 504 loan datasets into structured interim analytical datasets.

The preprocessing process preserves original source values and adds standardized fields, validation metadata, dataset lineage, and exact duplicate identification.

Original source datasets remain unchanged.

## 2. Dataset Coverage

Six original SBA datasets were processed.

| Dataset | Records Processed |
|---|---:|
| 504 FY1991–2009 | 111,066 |
| 504 FY2010–Present | 119,599 |
| 7(a) FY1991–1999 | 337,033 |
| 7(a) FY2000–2009 | 690,333 |
| 7(a) FY2010–2019 | 545,751 |
| 7(a) FY2020–Present | 403,644 |
| **Total** | **2,207,426** |

## 3. Preprocessing Operations

The preprocessing engine performs:

- Categorical value normalization.
- Numeric value validation and parsing.
- Date format validation and parsing.
- Required-field checks.
- Program identification and consistency checks.
- Dataset lineage tracking.
- Exact duplicate detection.
- Quality flag generation.

Original source columns are retained alongside the additional analytical fields.

## 4. Duplicate Detection

Exact duplicate detection is implemented using SHA-256 row hashes and a temporary disk-backed SQLite index.

Duplicate identification is based on original source values.

Duplicate records are preserved and never automatically deleted.

Additional metadata columns:

- `is_exact_duplicate`
- `duplicate_group_id`
- `duplicate_occurrence_number`
- `duplicate_group_size`

### Full Dataset Duplicate Results

| Dataset | Duplicate Groups | Duplicate Member Rows | Extra Duplicate Rows |
|---|---:|---:|---:|
| 504 FY1991–2009 | 10 | 21 | 11 |
| 504 FY2010–Present | 36 | 94 | 58 |
| 7(a) FY1991–1999 | 86 | 199 | 113 |
| 7(a) FY2000–2009 | 199 | 477 | 278 |
| 7(a) FY2010–2019 | 886 | 2,022 | 1,136 |
| 7(a) FY2020–Present | 300 | 696 | 396 |
| **Total** | **1,517** | **3,509** | **1,992** |

## 5. Output Location

All six full interim datasets were generated under:

`02_Data/03_Interim/`

Output files:

- `interim_504_FY1991_2009.csv`
- `interim_504_FY2010_PRESENT.csv`
- `interim_7A_FY1991_1999.csv`
- `interim_7A_FY2000_2009.csv`
- `interim_7A_FY2010_2019.csv`
- `interim_7A_FY2020_PRESENT.csv`

## 6. Validation Results

### 6.1 Sample Validation

- 6 datasets processed.
- 6,000 sample records processed.
- Sample duplicate preservation verified.
- Duplicate metadata verified.

### 6.2 Full Dataset Validation

- All six datasets processed successfully.
- Source and output row counts matched.
- Original source columns were preserved.
- Duplicate metadata totals reconciled with the previous duplicate investigation.

### 6.3 Original Value Preservation

A streaming comparison was performed between all original source columns and corresponding interim output columns.

| Dataset | Rows Compared | Value Mismatches | Result |
|---|---:|---:|---|
| 504 FY1991–2009 | 111,066 | 0 | PASS |
| 504 FY2010–Present | 119,599 | 0 | PASS |
| 7(a) FY1991–1999 | 337,033 | 0 | PASS |
| 7(a) FY2000–2009 | 690,333 | 0 | PASS |
| 7(a) FY2010–2019 | 545,751 | 0 | PASS |
| 7(a) FY2020–Present | 403,644 | 0 | PASS |
| **Total** | **2,207,426** | **0** | **PASS** |

## 7. Final Processing Summary

| Validation Metric | Result |
|---|---:|
| Total datasets | 6 |
| Successful datasets | 6 |
| Failed datasets | 0 |
| Total records processed | 2,207,426 |
| Original value mismatches | 0 |
| Duplicate groups | 1,517 |
| Extra duplicate rows preserved | 1,992 |

## 8. Important Data Handling Decisions

1. Original source datasets are never modified.
2. Original source values are retained.
3. Missing values are not automatically imputed.
4. Zero values are not automatically treated as missing.
5. Program-specific fields are retained.
6. Exact duplicate rows are flagged but not deleted.
7. Outcome and post-outcome fields remain available for descriptive analysis; their suitability as model predictors must be assessed separately.
8. Preprocessing flags do not replace the broader data-quality investigation.

## 9. Limitations and Further Work

The preprocessing engine validates formats and selected required fields. It does not establish that every business value is semantically valid.

Further work remains necessary for:

- Date chronology and status consistency.
- Business-level anomaly investigation.
- Feature applicability and missingness assessment.
- Modeling eligibility and target definition.
- Additional automated unit and integration tests.

No automatic loan approval or rejection is performed.

## 10. Conclusion

The RISKVERSE AI preprocessing engine successfully processed 2,207,426 records across six SBA datasets.

All six datasets passed row-count validation, original column preservation checks, and complete original-value comparison.

A total of 1,517 exact duplicate groups containing 3,509 records were identified. All 1,992 extra duplicate rows were preserved.

**Status: Full preprocessing and original-value integrity validation completed successfully.**