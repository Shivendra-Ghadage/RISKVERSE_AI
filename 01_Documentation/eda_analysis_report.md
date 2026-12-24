# RISKVERSE AI
## Exploratory Data Analysis (EDA) Report

**Project:** RISKVERSE AI – AI-Powered Banking Intelligence & Risk Analytics Platform
**Dataset:** U.S. SBA 7(a) and 504 FOIA Loan Dataset
**Snapshot Date:** 2026-09-30
**Analysis Records:** 2,207,426
**Status:** EDA Analysis Completed and Output Validation Passed

---

## 1. Executive Summary

Exploratory Data Analysis was conducted on six preprocessed SBA 7(a) and 504 datasets containing 2,207,426 records.

The analysis examined loan trends, loan-status distributions, industry patterns, business characteristics, geographic lending patterns, numerical distributions, missing values, and potential anomalies.

The analysis was performed using Python, Pandas, NumPy and Matplotlib in Jupyter Notebook.

The original SBA records were preserved. No automatic deletion, blanket imputation, or arbitrary correction of source values was performed.

## 2. Dataset Overview

| Dataset | Records |
|---|---:|
| 504 FY1991–FY2009 | 111,066 |
| 504 FY2010–Present | 119,599 |
| 7(a) FY1991–1999 | 337,033 |
| 7(a) FY2000–2009 | 690,333 |
| 7(a) FY2010–2019 | 545,751 |
| 7(a) FY2020–Present | 403,644 |
| **Total** | **2,207,426** |

The six datasets were processed separately to preserve program-specific fields and historical differences.

## 3. EDA Scope

The following areas were investigated:

1. Dataset profiling and missing-value analysis.
2. Loan trends by fiscal year.
3. Loan-status distribution.
4. Industry-wise lending analysis using NAICS.
5. Business age and business type analysis.
6. Geographic lending distribution.
7. Loan approval amount distribution.
8. Numerical percentiles and outlier investigation.
9. Negative Gross Approval investigation.
10. Aggregation and reconciliation validation.

## 4. Loan Trends and Status Analysis

Loan records were aggregated by approval fiscal year and normalized loan status.

The analysis identified differences in recorded loan volumes and status distributions across historical cohorts.

Key observations:

- PIF is a major recorded status across the historical datasets.
- CHGOFF records represent charged-off loans.
- EXEMPT records represent undisclosed outcomes and must not be interpreted as successful or unsuccessful outcomes.
- Recent cohorts contain substantial EXEMPT and other unresolved status records.

**Important limitation:** These counts represent source records, not verified unique loans. The dataset does not provide an explicit loan identifier.

GrossApproval represents recorded approval amounts and must not be interpreted as actual disbursed amounts.

## 5. Industry Analysis

Industry analysis used NAICS codes and their associated descriptions.

The analysis examined:

- Industry-wise record counts.
- Recorded GrossApproval totals.
- Missing NAICS information.
- Industry distribution differences between 7(a) and 504.

Restaurants, healthcare-related businesses, automotive services, hotels and other service industries appear among the frequently recorded industry categories.

Historical industry comparisons require caution because NAICS availability is incomplete in some older cohorts.

NAICS codes can also have multiple descriptions. Original descriptions were retained instead of applying unsupported category mappings.

## 6. Business Characteristics Analysis

### 6.1 Business Age

BusinessAge categories were examined across the six datasets.

The analysis identified historical differences in category labels and category distributions.

BusinessAge categories were preserved rather than forcing them into a common age classification without a verified mapping.

### 6.2 Business Type

Corporation is the largest recorded business-type category across all six datasets.

Individual and Partnership records are also present.

Missing and explicitly unknown values must remain distinguishable during subsequent feature engineering.

## 7. Geographic Lending Analysis

Geographic analysis examined the distribution of SBA loan records and recorded approval amounts across available geographic fields.

The analysis generated state-wise reports and visualizations for the 7(a) and 504 programs.

Geographic comparisons should be interpreted in the context of record counts, program differences and historical coverage.

Geographic concentration does not independently establish differences in borrower credit risk.

## 8. Loan Amount Analysis

Numerical loan amount analysis examined the distribution of financial variables across the two programs.

The investigation included:

- Distribution summaries.
- Percentile analysis.
- Extreme-value identification.
- Zero and negative value checks.
- Program-level comparisons.

**Important:** GrossApproval has different program-specific meanings. In 7(a), it represents the total loan amount; in 504, it represents the SBA/CDC loan amount. Direct economic equivalence should not be assumed.

## 9. Numerical Anomaly Investigation

The investigation identified three unusual GrossApproval values in the historical 7(a) FY1991–1999 dataset:

| Source Row | Approval FY | GrossApproval |
|---:|---:|---:|
| 68,415 | 1994 | 0 |
| 122,762 | 1995 | -120,000 |
| 293,405 | 1999 | 0 |

One negative GrossApproval record was also associated with a negative SBAGuaranteedApproval value.

The original values were preserved.

The negative record is documented as an unresolved historical financial anomaly. Its underlying cause cannot be established using the available fields alone.

## 10. Data Quality and Analytical Limitations

The following limitations must be considered in subsequent analysis:

1. The dataset does not contain an explicit loan identifier.
2. Exact duplicate records must not automatically be treated as separate valid loans or deleted without a documented decision.
3. EXEMPT outcomes are undisclosed and cannot be classified as PIF or CHGOFF.
4. Historical feature availability varies across approval cohorts.
5. BusinessAge and ProcessingMethod categories can differ historically.
6. NAICS information is incomplete in some historical cohorts.
7. JobsSupported is lender-reported and is not audited or validated by SBA.
8. GrossApproval has different meanings across the two programs.
9. Outcome-related fields must not be used as pre-approval predictors.
10. Descriptive charge-off ratios are not validated default probabilities.

## 11. EDA Output Validation

The final EDA output validation checked the expected report and visualization files.

| Validation Metric | Result |
|---|---:|
| Expected output files | 56 |
| Files present and non-empty | 56 |
| Missing or empty files | 0 |
| Failed checks | 0 |

**Validation Status: PASS**

Validation report:

`10_Reports/analytics/eda_final_output_validation.csv`

This validation establishes file existence and non-zero size. It does not independently certify every chart or report's analytical correctness.

## 12. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Analysis and processing |
| Pandas | Data manipulation |
| NumPy | Numerical calculations |
| Matplotlib | Data visualization |
| Jupyter Notebook | Exploratory analysis |
| CSV | Analytical reports and outputs |

## 13. Conclusion

The exploratory analysis of 2,207,426 SBA loan records has been completed across all six source datasets.

The work provides an analytical foundation for understanding loan trends, status distributions, industry patterns, business characteristics, geographic lending patterns and numerical data quality.

The findings also establish important limitations for subsequent SQL analytics and credit-risk modeling.

The EDA outputs have passed the final file-existence validation with 56 out of 56 expected files present and non-empty.

The project can now proceed to the next milestone: MySQL database design and SQL-based business analytics.

---

**RISKVERSE AI**
*AI-Powered Banking Intelligence & Risk Analytics Platform*