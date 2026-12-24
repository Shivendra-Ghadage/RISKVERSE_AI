# RISKVERSE AI
## Data Quality Decision Register

**Project:** RISKVERSE AI  
**Dataset:** U.S. SBA 7(a) and 504 FOIA Loan Dataset  
**Snapshot Date:** 2026-09-30  
**Status:** Initial decisions documented  
**Purpose:** Record data-quality findings and establish controlled data-cleaning decisions.

---

## 1. Dataset Integrity

| Check | Finding | Decision |
|---|---|---|
| Source files | 6 CSV files | Preserve all original files |
| Total records | 2,207,426 | Retain source records |
| Dataset schemas | 39 columns for 504; 42 for 7(a) | Handle program-specific fields separately |
| Malformed CSV rows | 0 | No structural correction required |
| Exact duplicates | Identified in all six datasets | Do not delete automatically |
| Loan identifier | No explicit loan ID identified during inspection | Do not invent a unique loan identifier |

## 2. Duplicate Records

**Verified duplicate extra-row counts:**

| Dataset | Exact Duplicate Extra Rows |
|---|---:|
| 504 FY1991–FY2009 | 11 |
| 504 FY2010–Present | 58 |
| 7(a) FY1991–1999 | 113 |
| 7(a) FY2000–2009 | 278 |
| 7(a) FY2010–2019 | 1,136 |
| 7(a) FY2020–Present | 396 |
| **Total** | **1,992** |

**Decision:**
- Preserve all original records.
- Do not automatically remove exact duplicates.
- Investigate duplicate patterns and their source context.
- Document any future deduplication rule before applying it.

## 3. Missing Values

| Field / Category | Finding | Decision |
|---|---|---|
| FranchiseCode | High missingness | Preserve as categorical text; investigate usefulness |
| BankNCUANumber | Very high missingness | Do not automatically impute |
| InitialInterestRate | High missingness in older cohorts | Evaluate availability by period |
| NaicsCode | High missingness in oldest 7(a) cohort | Investigate missingness and modeling suitability |
| FirstDisbursementDate | Missing values and chronology anomalies | Preserve and flag |
| PaidInFullDate | Missing according to loan status | Do not impute outcome dates |
| ChargeOffDate | Missing according to loan status | Do not impute outcome dates |
| BusinessAge | Missing and historical category differences | Preserve categories; define missing-value strategy later |
| JobsSupported | Some missing values and valid zeros | Preserve zeros; investigate missingness |

**Decision:** No blanket row deletion or column deletion. Missing-value treatment must be field-specific and justified.

## 4. Loan Status Normalization

Observed status variations include `P I F` and `PIF`.

**Decision:**
- Trim leading and trailing whitespace.
- Convert status values to uppercase.
- Remove internal whitespace for status normalization.
- Normalize `P I F` to `PIF`.
- Preserve original source values in the original dataset.

### Modeling interpretation

| Normalized Status | Interpretation | Initial Modeling Decision |
|---|---|---|
| CHGOFF | Charged Off | Candidate positive class (1) |
| PIF | Paid In Full | Candidate negative class (0) |
| EXEMPT | Current status not disclosed | Exclude from initial binary target |
| CANCLD | Cancelled | Exclude from initial binary target |
| COMMIT | Undisbursed | Exclude from initial binary target |
| NOT FUNDED | Undisbursed | Exclude from initial binary target |
| CLOSED | Closed for another reason | Exclude pending investigation |

**Important:** These are candidate target definitions, not a finalized predictive modeling specification.

## 5. Date Quality

Identified findings:
- FirstDisbursementDate before ApprovalDate: 991 records.
- ChargeOffDate missing for CHGOFF: 64 records.
- PaidInFullDate missing for PIF: 2 records.
- PaidInFullDate before ApprovalDate: 6 records.
- Event dates after the 2026-09-30 snapshot: 27 records.

**Decision:**
- Preserve original date values.
- Create data-quality flags for anomalies.
- Do not automatically correct or delete dates.
- Do not use outcome dates as pre-approval model predictors.
- Investigate future-dated records before deciding how to use them.

## 6. Categorical Data

| Field | Decision |
|---|---|
| Program | Trim and uppercase; normalize `7A` and `504` |
| BusinessType | Trim and normalize whitespace |
| BusinessAge | Trim and normalize whitespace; preserve categories |
| ProcessingMethod | Preserve historical program-specific categories |
| FixedorVariableInterestInd | Trim; preserve valid source labels |
| RevolverStatus | Trim; preserve source values |
| CollateralInd | Trim; preserve source values |
| SoldSecMrktInd | Trim; treat blank/whitespace-only values as missing |
| FranchiseCode | Preserve as text, including alphanumeric codes |
| ProjectCounty | Preserve as text |

**Decision:** Do not merge historical categories without a verified mapping.

## 7. Numerical Data

| Field | Finding | Decision |
|---|---|---|
| GrossApproval | A few zero/negative values | Flag and investigate; do not replace automatically |
| SBAGuaranteedApproval | A few zero/negative values | Flag and investigate |
| TermInMonths | Zero and values above 360 | Flag; do not impose an arbitrary cap |
| InitialInterestRate | Zero and unusually high values | Investigate by cohort; do not automatically replace |
| JobsSupported | Zero values present | Preserve zero values |
| GrossChargeOffAmount | Outcome-related field | Exclude from pre-approval predictors |
| ThirdPartyDollars | 504-specific field | Preserve; investigate missingness and zeros |
| CongressionalDistrict | Zero values present | Verify meaning before treating zero as missing |

## 8. Target Leakage Prevention

For an intended pre-approval risk prediction task:

**Potential target:**
- CHGOFF = 1
- PIF = 0

**Exclude from predictors:**
- LoanStatus (when used as target)
- PaidInFullDate
- ChargeOffDate
- GrossChargeOffAmount

Other fields, including JobsSupported and FirstDisbursementDate, require prediction-timing review before they can be considered predictors.

A valid prediction model must use only information available at its defined prediction point.

## 9. Data Preservation Rules

1. Original SBA files are read-only.
2. Never overwrite original source files.
3. Every transformation must be reproducible.
4. Preserve source values when normalizing fields.
5. Document cleaning decisions and rejected records.
6. Do not invent missing identifiers or values.
7. Keep 7(a) and 504 program-specific differences visible.
8. Distinguish unknown, missing, zero, and not applicable values.
9. Record all data-quality flags.
10. Do not claim predictive performance until leakage and temporal validity are evaluated.

## 10. Pending Investigations

| ID | Investigation | Status |
|---|---|---|
| DQ-001 | Investigate exact duplicate patterns | Completed; deduplication decision pending |
| DQ-002 | Establish prediction timing | Initial investigation completed; feature eligibility pending |
| DQ-003 | Review feature availability by historical cohort | Investigation completed; feature selection pending |
| DQ-004 | Investigate date anomalies | Investigation completed |
| DQ-005 | Define missing-value treatment | Investigation completed; treatment strategy pending |
| DQ-006 | Define 7(a) and 504 modeling strategy | Open; final modeling strategy pending |
| DQ-007 | Validate candidate target population | Pending |
| DQ-008 | Establish leakage-safe feature list | Pending |
| DQ-009 | Investigate negative Gross Approval in historical 7(a) record | Investigated – Unresolved |

---

## 11. Exact Duplicate Investigation Results

Investigation completed across all six original SBA datasets.

| Dataset | Duplicate Groups | Extra Rows |
|---|---:|---:|
| 504 FY1991–FY2009 | 10 | 11 |
| 504 FY2010–Present | 36 | 58 |
| 7(a) FY1991–1999 | 86 | 113 |
| 7(a) FY2000–2009 | 199 | 278 |
| 7(a) FY2010–2019 | 886 | 1,136 |
| 7(a) FY2020–Present | 300 | 396 |
| Total | 1,517 | 1,992 |

### Status Distribution

| Loan Status | Duplicate Groups |
|---|---:|
| CANCLD | 1,106 |
| P I F | 336 |
| EXEMPT | 67 |
| COMMIT | 6 |
| PIF | 2 |

### Decision

- Exact duplicate groups have been identified and documented.
- Original source datasets remain unchanged.
- No duplicate records will be deleted at this stage.
- Raw status values will be preserved in original data.
- P I F and PIF will be normalized during downstream processing.
- Deduplication requires a documented rule and further source-context assessment.

**Investigation reports:**
- `02_Data/metadata/duplicate_investigation_report.csv`
- `02_Data/metadata/duplicate_pattern_analysis.csv`

**DQ-001 Status:** Investigation completed; deduplication decision pending.

## 12. Prediction Timing Investigation

**Investigation ID:** DQ-002  
**Status:** Initial investigation completed; feature eligibility pending.

### Generated Reports

- `02_Data/metadata/prediction_timing_field_report.csv`
- `02_Data/metadata/prediction_timing_chronology_report.csv`

### Initial Feature Assessment

| Field | Initial Assessment | Decision |
|---|---|---|
| ApprovalDate | Approval event date | Reference date |
| FirstDisbursementDate | Generally post-approval | Exclude from pre-approval predictors |
| InitialInterestRate | Recorded rate at approval; actual availability requires verification | Pending |
| JobsSupported | Lender-reported; measurement timing unknown | Pending |
| LoanStatus | Current loan outcome/status | Candidate target |
| PaidInFullDate | Outcome event date | Exclude from predictors |
| ChargeOffDate | Adverse outcome event date | Exclude from predictors |
| GrossChargeOffAmount | Outcome-related financial amount | Exclude from predictors |

### Chronology Findings

- FirstDisbursementDate before ApprovalDate: 991 records.
- FirstDisbursementDate after ApprovalDate: observed across all six datasets.
- PaidInFullDate before ApprovalDate: 6 records.
- ChargeOffDate after the dataset snapshot: 21 records.
- InitialInterestRate is not available in the 504 dataset schemas.

### Modeling Principles

1. Define the prediction point before selecting model features.
2. Use only information demonstrably available at the prediction point.
3. Exclude outcome-related fields from predictors.
4. Preserve original dates and values.
5. Investigate chronology anomalies instead of automatically correcting them.
6. Treat JobsSupported as timing-unverified.
7. Evaluate InitialInterestRate availability by historical cohort.
8. Do not assume current snapshot data represents historical feature availability.

**Decision:** No model feature list is finalized yet. Feature eligibility requires further evidence and temporal validation.

## 13. Historical Feature Availability Investigation

**Investigation ID:** DQ-003  
**Status:** Initial investigation completed.

### Generated Report

`02_Data/metadata/historical_feature_availability_report.csv`

Total report records: 432.

### Key Findings

| Feature | Historical Finding | Decision |
|---|---|---|
| InitialInterestRate | Absent in 504; 0% coverage in oldest 7(a); 5.31% in FY2000–2009 | Cohort-specific evaluation |
| NaicsCode | 45.38% coverage in 7(a) FY1991–1999 | Investigate historical missingness |
| BusinessAge | 99.55–100% coverage | Retain for further evaluation |
| ProcessingMethod | 100% coverage | Retain for further evaluation |
| JobsSupported | 99.98–100% coverage | Timing verification required |
| GrossApproval | 100% coverage | Retain for further evaluation |

### Decisions

1. Do not remove features solely because of historical missingness.
2. Do not treat schema-absent fields as ordinary missing values.
3. Evaluate InitialInterestRate separately by program and historical cohort.
4. Investigate NaicsCode missingness before selecting a modeling population.
5. Preserve historical BusinessAge and ProcessingMethod categories.
6. Do not assume JobsSupported was available at loan approval.
7. Preserve original values and schemas.

### Modeling Implications

Historical feature availability differs across cohorts. A single model using all historical records may introduce cohort-related missingness and inconsistent feature coverage.

Separate cohort evaluation and program-specific modeling strategies must be considered before final model design.

**DQ-003 Status:** Investigation completed; feature selection pending.
## 14. Date Anomaly Investigation

**Investigation ID:** DQ-004  
**Status:** Investigation completed.

### Generated Reports

- `02_Data/metadata/date_anomaly_summary.csv`
- `02_Data/metadata/date_anomalies_by_status.csv`
- `02_Data/metadata/date_anomalies_by_approval_year.csv`

### Findings

| Date Anomaly | Affected Records |
|---|---:|
| FirstDisbursementDate before ApprovalDate | 991 |
| ChargeOffDate after AsOfDate | 21 |
| CHGOFF without ChargeOffDate | 64 |
| PaidInFullDate before ApprovalDate | 6 |
| PIF without PaidInFullDate | 2 |
| Total issue occurrences | 1,084 |

Note: Issue occurrences are not necessarily unique affected records.

### Decisions

1. Preserve all original date values.
2. Do not automatically correct dates preceding approval.
3. Do not replace future event dates with snapshot dates.
4. Do not impute missing outcome dates.
5. Create separate quality flags for identified date anomalies.
6. Exclude outcome dates from pre-approval model predictors.
7. Investigate anomalous records before deciding whether they qualify for modeling.
8. Keep original source files unchanged.

### Modeling Implications

- FirstDisbursementDate is generally a post-approval event and is not eligible for a pre-approval prediction model.
- PaidInFullDate and ChargeOffDate are outcome-related fields.
- AsOfDate represents the dataset snapshot reference.
- Historical date inconsistencies must be considered during temporal validation.

**DQ-004 Status:** Investigation completed; date treatment rules documented.

## 15. Missing Value Pattern Investigation

**Investigation ID:** DQ-005  
**Status:** Investigation completed.

### Generated Reports

- `02_Data/metadata/missing_value_overall_report.csv`
- `02_Data/metadata/missing_value_by_status_report.csv`
- `02_Data/metadata/missing_value_by_approval_year_report.csv`

### Key Findings

| Feature | Finding | Initial Decision |
|---|---|---|
| InitialInterestRate | High historical missingness in older 7(a) cohorts | Cohort-specific evaluation |
| NaicsCode | 54.62% missing in oldest 7(a) cohort | Investigate before treatment |
| FranchiseCode | 87.93–94.26% missing | Preserve as categorical; assess usefulness |
| BusinessAge | Very low missingness | Retain; evaluate missing values |
| ProcessingMethod | Fully populated | Retain for evaluation |
| GrossApproval | Fully populated | Retain for evaluation |
| JobsSupported | Very low missingness | Verify prediction timing |
| FirstDisbursementDate | 12.10–19.37% missing | Preserve and flag |
| PaidInFullDate | Status-dependent missingness | Do not impute |
| ChargeOffDate | Status-dependent missingness | Do not impute |

### Schema-Dependent Fields

- InitialInterestRate and SBAGuaranteedApproval are absent from 504 schemas.
- ThirdPartyDollars is absent from 7(a) schemas.
- Schema-absent fields must be classified as NOT_APPLICABLE rather than missing.

### Missing Value Treatment Decisions

1. Do not apply blanket missing-value imputation.
2. Do not automatically delete records with missing values.
3. Distinguish missing, zero, blank, and not applicable.
4. Preserve original source values.
5. Investigate missingness by loan status and historical cohort.
6. Do not impute outcome-related dates.
7. Evaluate missing-value indicators for suitable model features.
8. Select imputation methods only after defining the modeling population and prediction point.
9. Evaluate whether missingness itself introduces historical cohort bias.

**DQ-005 Status:** Investigation completed; field-specific treatment strategy pending.

## 16. Program Feature Distribution and Numeric Anomaly Investigation

**Investigation ID:** DQ-006  
**Status:** Feature-distribution investigation completed; final modeling strategy pending.

### Generated Reports

- `02_Data/metadata/program_feature_availability_comparison.csv`
- `02_Data/metadata/program_categorical_distributions.csv`
- `02_Data/metadata/program_numeric_distributions.csv`
- `02_Data/metadata/program_distribution_processing_summary.csv`
- `02_Data/metadata/numeric_distribution_anomaly_records.csv`

### 16.1 Feature Availability Comparison

The program-level comparison covered six features.

| Feature | 7(a) Missing | 504 Missing | Finding |
|---|---:|---:|---|
| BusinessAge | 0.1081% | 0.2436% | Available in both programs |
| GrossApproval | 0.0000% | 0.0000% | Fully populated in both programs |
| InitialInterestRate | 50.1194% | Not applicable | Absent from 504 schema |
| JobsSupported | 0.0032% | 0.0000% | Almost fully populated |
| NaicsCode | 10.3123% | 9.5038% | Partially populated in both programs |
| ProcessingMethod | 0.0000% | 0.0000% | Fully populated in both programs |

The comparison aggregates missing and populated record counts across the source datasets. Schema-absent fields are classified as `NOT_APPLICABLE`, not as ordinary missing values.

### 16.2 Numeric Feature Distribution

Numeric statistics were calculated across all valid records. Percentiles were estimated using deterministic reservoir samples of up to 20,000 records per program and feature.

| Metric | 7(a) | 504 |
|---|---:|---:|
| GrossApproval mean | 309,639.98 | 662,085.49 |
| GrossApproval sample median | 100,000 | 424,000 |
| GrossApproval sample P90 | 794,640 | 1,424,000 |
| JobsSupported mean | 7.99 | 14.95 |
| JobsSupported sample median | 3 | 7 |
| JobsSupported sample P90 | 19 | 32 |
| JobsSupported zero values | 588,142 | 11,014 |
| JobsSupported missing values | 63 | 0 |

**Interpretation and limitations:**

1. The descriptive distributions differ between programs.
2. `GrossApproval` has different program-specific meanings: the 7(a) amount represents the total loan amount, while the 504 amount represents the SBA/CDC loan amount. Direct economic equivalence must not be assumed.
3. `JobsSupported` is lender-reported and is not audited or validated by SBA. Large values are not automatically errors.
4. Percentiles are sample estimates; means, standard deviations, minimums and maximums were calculated across all valid records.
5. These are descriptive comparisons, not evidence of predictive power or proof that a combined model will or will not work.

### 16.3 Categorical Feature Distribution

The categorical comparison covered `BusinessAge`, `ProcessingMethod` and `NaicsCode`.

Key observations:

- `BusinessAge` category proportions differ substantially. The category “Less than 4 years old but at least 3” accounts for 30.5710% of 7(a) records and 60.8003% of 504 records.
- `ProcessingMethod` values are program-specific. The leading 7(a) categories include SBA Express Program (40.6022%) and Preferred Lenders Program (31.4166%). The leading 504 categories include Accredited Lenders Program (48.1014%) and 504 Basic (41.7835%).
- Both programs contain common NAICS codes, but their category proportions differ. Missing NAICS values account for 10.3123% of 7(a) records and 9.5038% of 504 records.

The categorical report retains up to the top 30 categories per program and feature. Where more than 30 categories exist, the report is not a complete category listing. No historical categories have been merged or remapped as part of this investigation.

### 16.4 Numeric Anomaly Investigation

All six source CSV files were scanned. A total of 2,207,426 records were processed.

| Anomaly | Program | Count |
|---|---|---:|
| GrossApproval equal to zero | 7(a) | 2 |
| GrossApproval below zero | 7(a) | 1 |
| GrossApproval missing or invalid | Both | 0 |
| JobsSupported below zero | Both | 0 |
| JobsSupported missing | 7(a) | 63 |
| JobsSupported missing | 504 | 0 |

The three GrossApproval anomalies were found in `FOIA_7a_FY1991_FY1999_asof_260930.csv`:

| Source Row | Approval FY | Approval Date | Loan Status | GrossApproval |
|---:|---:|---|---|---:|
| 68,415 | 1994 | 1993-10-01 | P I F | 0.0 |
| 122,762 | 1995 | 1995-01-30 | P I F | -120,000.0 |
| 293,405 | 1999 | 1998-10-01 | P I F | 0.0 |

These records are identified for further review. Their original values must remain unchanged. They must not be automatically deleted, replaced or treated as valid positive loan amounts without further source-context assessment.

### 16.5 Extreme JobsSupported Review

The investigation retained the 20 highest positive `JobsSupported` observations per program for inspection.

- Highest observed 7(a) value in the retained records: 9,500.
- Highest observed 504 value in the retained records: 9,994.
- No negative `JobsSupported` values were identified.
- The inspected high values occur across multiple approval years and loan statuses, including PIF, CHGOFF and CANCLD.

These observations are not automatically data errors. Since the field is lender-reported and SBA does not audit or validate it, high values must be preserved pending contextual review. Do not impose arbitrary caps or remove extreme values solely because they are large.

### 16.6 Decisions and Modeling Implications

1. Preserve all original SBA records and source values.
2. Do not automatically delete or replace the three anomalous `GrossApproval` values.
3. Flag anomalous `GrossApproval` records for further review and define model-specific eligibility rules before training.
4. Preserve valid zero values in `JobsSupported`; distinguish zero from missing.
5. Do not automatically cap or remove high `JobsSupported` values.
6. Treat `ProcessingMethod` as program-specific; do not assume category labels are interchangeable across 7(a) and 504.
7. Preserve `BusinessAge` categories until a verified cross-program and historical mapping is established.
8. Keep `InitialInterestRate` unavailable for 504; do not fabricate or impute it as though it were collected by that program.
9. Treat `GrossApproval` carefully in cross-program analysis because its program-specific meaning differs.
10. Continue to treat `JobsSupported` as timing-unverified for a pre-approval prediction task.
11. Do not infer that feature availability or similar missingness rates establish that the programs can be modeled together.
12. Evaluate program-specific distributions, outcome-label coverage, target definition, cohort effects and prediction-time feature eligibility before choosing a combined or separate modeling strategy.

### Modeling Implications

The programs share several populated fields, but their feature distributions, processing categories, lending structures and outcome disclosure patterns differ. A combined model remains a candidate for further evaluation, not an approved design. Separate program models also remain under consideration.

No final 7(a)/504 modeling strategy or leakage-safe feature list is approved by this investigation.

**DQ-006 Status:** Feature availability, outcome maturity and feature-distribution investigations completed; final modeling strategy pending.

## 17. Temporal Stability Investigation

**DQ-006 – Program Modeling Strategy Investigation**

**Status:** Temporal stability investigation completed. Final modeling strategy remains pending.

### 17.1 Objective

Investigate year-wise variation in observed charge-off rates across SBA 7(a) and 504 approval cohorts to understand temporal differences and potential implications for credit-risk model development.

### 17.2 Reports Generated

- `program_temporal_stability_report.csv`
- `program_temporal_stability_summary.csv`

Input report: `program_yearly_outcomes_report.csv`

Total cohorts analysed: 72 (36 for each program).

### 17.3 Program-Level Results

| Metric | 504 | 7(a) |
|---|---:|---:|
| Mean cohort charge-off rate | 6.1071% | 12.9730% |
| Median cohort charge-off rate | 3.4444% | 12.1491% |
| Minimum observed rate | 0.0000% | 1.2658% |
| Maximum observed rate | 26.1119% | 36.9534% |
| Cohorts with resolved outcomes | 35 | 36 |

Mean absolute year-over-year change:
- 504: 1.6802 percentage points.
- 7(a): 3.0152 percentage points.

These are descriptive statistics calculated from individual cohort rates, not weighted portfolio-level default rates.

### 17.4 Historical Findings

- Both programs show substantial observed charge-off rate variation across approval years.
- 504 recorded a decline from 26.1119% in FY2007 to 7.7388% in FY2009.
- 7(a) recorded a decline from 36.9534% in FY2007 to 14.9045% in FY2009.
- 7(a) shows greater observed year-to-year variation in the analysed cohorts.
- Recent approval cohorts have incomplete outcome disclosure and must be interpreted cautiously.

### 17.5 Data Interpretation Limitations

1. Candidate charge-off rates use only CHGOFF and PIF records.
2. EXEMPT records have undisclosed outcomes and are excluded from candidate rate calculations.
3. Recent cohorts may have incomplete outcome resolution or disclosure.
4. FY2025 504 has zero observed CHGOFF among only 37 resolved records. This does not establish low risk.
5. FY2026 7(a) has only three observed CHGOFF records.
6. FY2026 504 has no resolved outcomes, so its cohort rate is undefined.
7. Cohort-level means and medians must not be interpreted as validated default probabilities.
8. Temporal variation alone does not establish that separate models outperform a combined model.

### 17.6 Decisions

- Preserve all original approval-year observations.
- Do not automatically exclude cohorts based only on observed charge-off rates.
- Do not interpret zero observed charge-offs as zero underlying risk.
- Treat recent cohorts with insufficient outcome support as limited-evidence cohorts.
- Consider temporal validation and cohort effects during subsequent model design.
- Keep program-specific feature meaning and availability under consideration.
- No final 7(a) versus 504 model strategy is approved at this stage.

**DQ-006 remains open pending further investigation and final modeling strategy assessment.**

## 18. Outcome-Based Feature Relationship Investigation

**DQ-006 – Program Modeling Strategy Investigation**

**Status:** Exploratory outcome-based feature relationship investigation completed. Final modeling strategy remains pending.

### 18.1 Objective

Investigate the historical relationship between selected business characteristics and resolved loan outcomes across SBA 7(a) and 504 programs.

The analysis was restricted to:
- CHGOFF – Charged Off
- PIF – Paid In Full

Other statuses, including EXEMPT, CANCLD, COMMIT and NOT FUNDED, were excluded from category-level outcome rate calculations.

### 18.2 Reports Generated

- `outcome_feature_relationships_report.csv`
- `outcome_feature_relationships_summary.csv`

Six source CSV files were processed, covering 2,207,426 records and 2,817 feature-category combinations.

### 18.3 Program-Level Reconciliation

| Metric | 504 | 7(a) |
|---|---:|---:|
| Total records | 230,665 | 1,976,761 |
| CHGOFF | 11,788 | 222,294 |
| PIF | 115,932 | 1,189,078 |
| Resolved records | 127,720 | 1,411,372 |
| Excluded records | 102,945 | 565,389 |

Program-level reconciliation passed.

### 18.4 Selected Category-Level Findings

**BusinessAge**

| Category | 504 observed CHGOFF % | 7(a) observed CHGOFF % |
|---|---:|---:|
| New, less than 1 year old | 18.2370% | 18.3032% |
| Less than 4 years old but at least 3 | 8.6555% | 15.5945% |

**BusinessType**

| Category | 504 observed CHGOFF % | 7(a) observed CHGOFF % |
|---|---:|---:|
| Corporation | 9.4130% | 15.1689% |
| Individual | 8.3109% | 18.1688% |
| Missing | 6.9418% | 37.2704% |

**CollateralInd**

| Category | 504 observed CHGOFF % | 7(a) observed CHGOFF % |
|---|---:|---:|
| N | 12.2808% | 15.8794% |
| Y | 3.1347% | 15.6056% |
| Missing | 3.7325% | 12.8026% |

**ProcessingMethod**

Selected results:
- 504 Basic: 9.3890%.
- Accredited Lenders Program (504): 8.5358%.
- SBA Express Program (7a): 17.2946%.
- Preferred Lenders Program (7a): 13.0497%.

### 18.5 Missing Category Findings

| Feature | 504 missing records | 7(a) missing records |
|---|---:|---:|
| BusinessAge | 175 | 1,465 |
| BusinessType | 533 | 3,920 |
| CollateralInd | 1,286 | 16,192 |
| NaicsCode | 18,371 | 175,822 |
Missing categories were retained as separate categories during this investigation.

### 18.6 Interpretation and Limitations

1. Category-level rates represent CHGOFF divided by CHGOFF plus PIF within each category.
2. These are descriptive historical associations, not causal effects or validated prediction probabilities.
3. Approval-year composition can influence pooled category-level rates.
4. Historical feature definitions and availability may differ between cohorts.
5. Missing categories may reflect systematic disclosure or data collection patterns.
6. Category counts must be considered when interpreting rates.
7. Differences in ProcessingMethod categories indicate that program-specific feature treatment may be necessary.
8. CollateralInd associations must not be interpreted as evidence that collateral independently causes a reduction in charge-off risk.
9. These results alone do not establish whether separate or combined models will perform better.

### 18.7 Decisions

- Preserve the original source values.
- Retain missing categories during exploratory investigation.
- Investigate feature availability and category consistency across historical cohorts.
- Consider program-specific categorical encoding and feature treatment.
- Avoid using pooled historical rates as direct model probabilities.
- Evaluate feature relationships using temporally appropriate validation before approving predictors.
- No final feature list or program modeling strategy is approved at this stage.

**DQ-006 remains open pending final feature suitability, temporal validation and program modeling strategy assessment.**

## 19. Cohort-Wise Feature Relationship Investigation

**DQ-006 – Program Modeling Strategy Investigation**

**Status:** Cohort-wise feature relationship investigation completed. Final modeling strategy remains pending.

### 19.1 Objective

Investigate whether selected business-feature and outcome relationships remain consistent across different SBA approval-year cohorts.

The analysis covers:
- BusinessAge
- BusinessType
- CollateralInd
- ProcessingMethod

Only CHGOFF and PIF records were included in outcome-based calculations.

### 19.2 Reports Generated

- `cohort_feature_relationships_report.csv`
- `cohort_feature_relationships_summary.csv`

Six original SBA CSV files were processed.

### 19.3 Processing and Reconciliation

| Metric | Result |
|---|---:|
| Total source records scanned | 2,207,426 |
| Resolved records | 1,539,092 |
| 504 cohorts with resolved outcomes | 35 |
| 7(a) cohorts with resolved outcomes | 36 |
| Total program-year cohorts | 71 |
| Feature-category combinations | 1,427 |
| Reconciliation | PASS |

504 FY2026 does not appear because no resolved CHGOFF or PIF outcomes were available for that cohort.

### 19.4 Observations

**BusinessAge**
- BusinessAge categories vary across historical approval cohorts.
- Older and newer category labels are not necessarily directly comparable.
- Category definitions and historical feature availability require investigation before consistent encoding.

**BusinessType**
- Corporation is the largest resolved category across many cohorts.
- Category-level outcome patterns vary across approval years.
- Small categories require cautious interpretation.

**CollateralInd**
- Both collateral-indicated and non-collateral-indicated records are present across many 7(a) cohorts.
- Recent 504 cohorts show predominantly Y observations.
- This distribution difference may influence pooled comparisons.

**ProcessingMethod**
- ProcessingMethod categories vary substantially across approval years.
- Program-specific and time-specific processing categories are present.
- Historical category mapping requires careful treatment before modeling.

### 19.5 Recent Cohort Limitations

- 504 FY2025 has 37 resolved records and zero observed CHGOFF.
- 504 FY2024 has only 123 resolved records.
- 7(a) FY2025 has 3,061 resolved records.
- 7(a) FY2026 has 237 resolved records and only 3 CHGOFF observations.
- Small category-level samples can produce unstable observed rates.

These observations must not be interpreted as evidence of low underlying risk.

### 19.6 Interpretation Limitations

1. Category-level rates are descriptive CHGOFF/PIF ratios.
2. Historical disclosure and outcome resolution differ by approval cohort.
3. Category definitions may change over time.
4. Pooled relationships can be affected by approval-year composition.
5. Small category counts can produce unstable rates.
6. Temporal association does not establish causation.
7. The analysis does not establish model performance or predictive importance.

### 19.7 Decisions

- Preserve original category values.
- Do not assume historical category labels are interchangeable.
- Investigate category harmonization before feature encoding.
- Consider program-specific and cohort-specific feature availability.
- Apply minimum-support checks during later feature engineering and validation, with documented justification.
- Do not automatically remove historical cohorts based only on observed rates.
- No final feature list or 7(a) versus 504 modeling strategy is approved.

**DQ-006 remains open pending category harmonization, feature suitability assessment and final model strategy evaluation.**

## 20. Historical Category Harmonization Investigation

### Objective
Investigate categorical feature labels across SBA 7(a) and 504 programs and historical approval-year cohorts to identify differences that may affect feature engineering and modeling.

### Scope
Four categorical features were investigated:
- BusinessAge
- BusinessType
- CollateralInd
- ProcessingMethod

### Input and Output Reports
- `category_harmonization_detail.csv`
- `category_harmonization_comparison.csv`

### Processing Summary
- Source files processed: 6
- Total records scanned: 2,207,426
- Features investigated: 4
- Cohort-level category combinations: 1,490
- Program-level comparison combinations: 76

### Key Findings

**1. BusinessAge**
- Both programs contain 11 category labels.
- The labels are consistent across the two programs in the comparison report.
- `Unanswered` and missing values are distinct and must not be combined without further justification.

**2. BusinessType**
- Both programs contain four categories: CORPORATION, INDIVIDUAL, PARTNERSHIP, and missing.
- No program-level label difference was identified.

**3. CollateralInd**
- Both programs contain three categories: Y, N, and missing.
- Original values are preserved.

**4. ProcessingMethod**
- 504 contains 8 categories.
- 7(a) contains 32 categories.
- Processing methods are program-specific and should not be forced into a common category structure without documented business justification.

### Data Quality and Harmonization Decisions

1. Preserve all original categorical labels.
2. Do not automatically merge, rename, or delete categories.
3. Keep missing and explicitly unanswered values separate.
4. Treat ProcessingMethod as a program-specific feature.
5. Review the official data dictionary before making any semantic category mappings.
6. Maintain original values for traceability and reproducibility.
7. Evaluate rare categories and historical availability during feature engineering.
8. Treat observed CHGOFF percentages as descriptive associations, not predictive probabilities or causal relationships.

### Conclusion

BusinessAge, BusinessType, and CollateralInd have matching category labels across 7(a) and 504 in the investigated data. ProcessingMethod has substantial program-specific differences.

The investigation supports preserving original category values and using program-aware feature engineering. No final category mapping or model strategy is approved at this stage.

**Status:** Investigation completed. Harmonization decisions pending further validation.

## 21. Rare Category and Category Frequency Stability Investigation

### Objective
Investigate categorical feature frequencies, rare categories, and historical availability across SBA 7(a) and 504 programs.

### Input and Output Reports
- `category_frequency_program_report.csv`
- `category_frequency_yearly_report.csv`
- `category_year_presence_stability.csv`

### Processing Summary
- Source files processed: 6
- Total records scanned: 2,207,426
- Features investigated: 4
- Program-level category records: 76
- Yearly category records: 1,490
- Rare investigation flags: 21

### Investigation Thresholds
- Rare count threshold: fewer than 100 records.
- Rare percentage threshold: below 0.1%.
- A category is flagged if either condition is satisfied.

These thresholds are investigation criteria only and are not automatic exclusion rules.

### Key Findings

**1. Rare Categories**

- 504 BusinessAge: 2 categories flagged.
- 504 ProcessingMethod: 2 categories flagged.
- 7(a) ProcessingMethod: 17 categories flagged.
- No rare categories were flagged for BusinessType or CollateralInd.

**2. Extremely Low-Frequency Categories**

Examples include:
- 7(a) Domestic Revolving Line of Credit: 1 record.
- 7(a) SBA Express Bridge Loan: 2 records.
- 7(a) Community Advantage RLOC: 5 records.
- 504 PCLP Debt Refinance: 16 records.

**3. Historical Category Availability**

Some categories occur in only a small proportion of the 36 observed approval-year cohorts.

Examples:
- 7(a) Domestic Revolving Line of Credit: 1 year.
- 7(a) SBA Express Bridge Loan: 1 year.
- 504 Commercial Real Estate Refinance Program: 2 years.
- 7(a) Small Loan Advantage Initiative: 7 years.

**4. Missing Category Availability**

CollateralInd missing values are concentrated in one approval year in each program:
- 504: 1,464 records.
- 7(a): 18,444 records.

This pattern requires historical schema and reporting-context consideration before any missing-value treatment.

### Data Quality and Modeling Decisions

1. Preserve all original category labels.
2. Do not automatically delete or merge rare categories.
3. Treat rare-category flags as investigation indicators only.
4. Review program-specific business meaning before any category grouping.
5. Consider historical category availability during temporal model validation.
6. Investigate missingness patterns before imputation or exclusion.
7. Evaluate unseen-category handling during model deployment preparation.
8. Do not interpret category absence in a cohort as proof that the category is invalid.

### Conclusion

ProcessingMethod contains the largest concentration of rare and historically limited categories. BusinessAge also contains some low-frequency categories in the 504 program.

These findings support program-aware and time-aware categorical feature engineering. No category removal, merging, or final modeling strategy is approved at this stage.

**Status:** Investigation completed. Feature-engineering decisions pending.

## 22. Categorical Missingness and Unseen Category Investigation

### Objective
Investigate missing categorical values and historical-to-later-period category availability across SBA 7(a) and 504 programs.

### Input and Output Reports
- `categorical_missingness_overall.csv`
- `categorical_missingness_yearly.csv`
- `categorical_unseen_category_report.csv`
- `categorical_yearly_availability.csv`

### Processing Summary
- Source files processed: 6
- Total records scanned: 2,207,426
- Features investigated: 4
- Overall missingness combinations: 8
- Year-wise missingness records: 288
- Historical comparison combinations: 8
- Year-wise category availability records: 1,380
- Missingness reconciliation: PASS

### Historical Comparison Periods
- Reference period: FY1991–FY2019
- Comparison period: FY2020–FY2026

The comparison identifies categories absent from the selected historical reference period. It does not represent a production deployment test.

### Key Findings

**1. Overall Missingness**

504:
- BusinessAge: 562 missing records (0.243643%).
- BusinessType: 672 missing records (0.291332%).
- CollateralInd: 1,464 missing records (0.634687%).
- ProcessingMethod: No missing records.

7(a):
- BusinessAge: 2,136 missing records (0.108056%).
- BusinessType: 4,569 missing records (0.231136%).
- CollateralInd: 18,444 missing records (0.933041%).
- ProcessingMethod: No missing records.


**2. Historical Concentration of CollateralInd Missingness**

- 504 FY1991: 1,464 out of 1,464 records missing.
- 7(a) FY1991: 18,444 out of 18,444 records missing.

This indicates complete field unavailability or non-reporting in the FY1991 cohorts. The pattern should be treated as a historical data availability issue rather than assumed to be random missingness.

**3. Other Missingness Patterns**

BusinessAge and BusinessType missing values occur across multiple historical years. Their overall missing percentages are relatively low, but year-wise patterns should be retained for further analysis.

**4. Unseen Category Comparison**

BusinessAge:
- No new categories in either program during FY2020–FY2026.
- Five historical categories per program were absent in the later comparison period.

BusinessType:
- No new categories identified in either program.

CollateralInd:
- No new categories identified in either program.

ProcessingMethod:
- 504: Three later-period categories absent from the reference period.
- 7(a): Six later-period categories absent from the reference period.

Examples include ALP Express, ALP Express Debt Refi, PCLP Debt Refinance, 7(a) WCP, Community Advantage RLOC, and MARC 7a General.

### Data Quality and Modeling Decisions

1. Preserve original categorical values.
2. Do not automatically impute or delete missing values.
3. Treat FY1991 CollateralInd missingness as a historical availability issue.
4. Evaluate missingness indicators during feature engineering.
5. Implement explicit unseen-category handling for ProcessingMethod.
6. Evaluate temporal category drift during model validation.
7. Do not treat historical categories absent in later years as invalid.
8. Keep historical comparison separate from actual model deployment validation.
9. No final imputation, category mapping, or exclusion decision is approved.

### Conclusion

The investigation identified a strong historical availability issue for CollateralInd in FY1991 across both programs. ProcessingMethod also demonstrates historical category changes, requiring program-aware and time-aware categorical feature engineering.

BusinessAge and BusinessType have comparatively low missingness and no newly observed categories in the later comparison period.

**Status:** Investigation completed. Missing-value and unseen-category handling decisions pending feature-engineering validation.

## 23. Numerical Feature Missingness and Applicability Investigation

### Objective
Investigate numerical feature availability, missing values, zero values, negative values, and program-specific applicability across SBA 7(a) and 504 datasets.

### Input and Output Reports
- `numeric_feature_missingness_overall.csv`
- `numeric_feature_missingness_yearly.csv`
- `numeric_feature_applicability.csv`

### Processing Summary
- Source files processed: 6
- Total records scanned: 2,207,426
- Numerical features investigated: 6
- Overall program-feature combinations: 12
- Year-wise applicable feature records: 324
- Numerical classification reconciliation: PASS

### Key Findings

**1. GrossApproval**
- 7(a): 2 zero values and 1 negative value.
- 504: No missing, zero, or negative values.
- The three 7(a) anomalies were previously identified in the numeric distribution investigation.

**2. JobsSupported**
- 7(a): 63 missing records and 588,142 zero values.
- 504: No missing records and 11,014 zero values.
- Zero values must not automatically be interpreted as missing or invalid.
- JobsSupported is lender-reported and not audited or validated by SBA.

**3. TermInMonths**
- 7(a): 1,369 zero values.
- 504: No missing, zero, or negative values.
- Zero-term records require further investigation before deciding on treatment.

**4. InitialInterestRate**
- Applicable only to 7(a).
- 990,741 missing records, representing approximately 50.1194%.
- 97 zero values.
- Missingness is strongly influenced by historical feature availability.
- This feature must be evaluated carefully for temporal modeling and cohort bias.

**5. SBAGuaranteedApproval**
- Applicable only to 7(a).
- No missing records.
- Three zero values and one negative value.
- The negative value requires anomaly-level review.

**6. ThirdPartyDollars**
- Applicable only to 504.
- 9,926 missing records, representing approximately 4.3032%.
- 18,087 zero values, representing approximately 7.8412%.
- Missing and zero values must remain separate.

### Program-Specific Applicability

7(a)-only fields:
- InitialInterestRate
- SBAGuaranteedApproval

504-only field:
- ThirdPartyDollars

These schema differences are NOT APPLICABLE conditions, not missing-value conditions.

### Data Quality and Modeling Decisions

1. Preserve original numerical values.
2. Keep missing, zero, negative, and not-applicable conditions separate.
3. Do not automatically replace zero values with missing values.
4. Do not perform blanket numerical imputation.
5. Investigate GrossApproval and SBAGuaranteedApproval negative values separately.
6. Investigate zero TermInMonths records.
7. Evaluate InitialInterestRate historical coverage before including it in a common temporal model.
8. Assess JobsSupported zero values using business meaning and reporting context.
9. Preserve program-specific feature applicability.
10. No outlier removal, transformation, imputation, or feature exclusion is approved at this stage.

### Conclusion

The numerical investigation identified significant historical missingness in InitialInterestRate, missing and zero values in ThirdPartyDollars, and substantial zero-value concentrations in JobsSupported.

The results support program-aware and time-aware numerical feature engineering. Additional anomaly and distribution investigations are required before final preprocessing decisions.

**Status:** Investigation completed. Numerical preprocessing decisions pending further validation.

## 24. Numerical Distribution and Outlier Investigation (DQ-006 – Numerical Analysis)

### 24.1 Objective

The objective of this investigation was to understand the numerical distribution, statistical characteristics, missingness, zero values, negative values and extreme observations across the numerical features of the SBA 7(a) and 504 datasets.

The investigation was performed to identify unusual numerical patterns and establish evidence-based preprocessing considerations without modifying the original source records.

### 24.2 Scope

Six numerical features were investigated:

1. GrossApproval
2. JobsSupported
3. TermInMonths
4. InitialInterestRate
5. SBAGuaranteedApproval
6. ThirdPartyDollars

All six original CSV files were processed, covering 2,207,426 records.

The investigation included:
- Overall numerical distribution analysis.
- Approval-year-wise numerical distribution analysis.
- Full-data mean and population standard deviation.
- Full-data minimum, maximum and skewness.
- Sample-based percentiles and interquartile range.
- Numerical zero, negative and missing-value analysis.
- Exact retention of extreme values with source file and source row references.

### 24.3 Statistical Methodology

The following methodology was implemented:

- Mean: calculated using all valid numerical records.
- Population standard deviation: calculated using all valid numerical records.
- Minimum and maximum: exact full-data values.
- Skewness: calculated using an online third-central-moment algorithm.
- Percentiles: calculated using reproducible reservoir sampling.
- IQR and extreme-value flags: calculated using the reservoir sample.
- Extreme observations: exact smallest and largest 100 values retained per applicable program-feature combination.

Sampling configuration:

- Overall sample limit: 50,000.
- Yearly sample limit: 10,000.
- Random seed: 20261222.
- Extreme values retained: 100 lowest and 100 highest per applicable combination.

### 24.4 Numerical Missingness and Applicability Findings

The following observations were identified:

- InitialInterestRate is not applicable to the 504 dataset because the field is absent from its source schema.
- SBAGuaranteedApproval is not applicable to the 504 dataset.
- ThirdPartyDollars is not applicable to the 7(a) dataset.
- InitialInterestRate has 990,741 missing values in the 7(a) dataset, representing approximately 50.12% of its records.
- ThirdPartyDollars has 9,926 missing values in the 504 dataset, representing approximately 4.30%.
- JobsSupported has 63 missing values in the 7(a) dataset and no missing values in the 504 dataset.

Missing, zero, negative and not-applicable values must remain separate data-quality classifications.

### 24.5 Zero and Negative Value Findings

The investigation identified:

**GrossApproval — 7(a):**
- Zero values: 2.
- Negative values: 1.
- Minimum: -120,000.

**SBAGuaranteedApproval — 7(a):**
- Zero values: 3.
- Negative values: 1.
- Minimum: -96,000.

**JobsSupported:**
- 7(a) zero values: 588,142.
- 504 zero values: 11,014.
- No negative values were identified.

**TermInMonths — 7(a):**
- Zero values: 1,369.
- Maximum observed value: 847.

These observations require feature-specific business interpretation. They must not be automatically deleted or replaced.

### 24.6 Distribution and Extreme-Value Findings

The numerical distributions show differences between the two lending programs.

- GrossApproval has different distribution characteristics across 7(a) and 504.
- JobsSupported exhibits substantial right skewness in both programs.
- ThirdPartyDollars has a highly right-skewed distribution in the 504 dataset.
- TermInMonths contains unusual values that require contextual review.
- InitialInterestRate has substantial historical missingness in the 7(a) dataset.

The extreme-value report retains exact source file and source row references for the lowest and highest observations.

An IQR flag or extreme-value ranking is an investigation indicator and does not independently establish that a record is invalid.

### 24.7 Generated Reports

The following reports were generated under `02_Data/metadata/`:

1. `numeric_distribution_overall.csv`
2. `numeric_distribution_yearly.csv`
3. `numeric_distribution_extremes.csv`
4. `numeric_distribution_processing_summary.csv`

### 24.8 Validation Results

- Six source files processed successfully.
- Total records scanned: 2,207,426.
- Overall report: 12 records.
- Yearly report: 324 records.
- Extreme-value report: 1,800 records.
- Processing summary: 9 records.
- Overall numerical classification reconciliation: PASS.
- Yearly-to-overall record reconciliation: PASS.
- Zero-valid-record yearly buckets retained correctly.
- Extreme-value rankings and source references verified.

### 24.9 Data Quality Decisions

1. Preserve all original numerical values.
2. Do not automatically delete zero or negative values.
3. Do not apply arbitrary upper or lower caps.
4. Do not perform blanket numerical imputation.
5. Treat missing and not-applicable fields separately.
6. Investigate negative GrossApproval and SBAGuaranteedApproval values.
7. Investigate zero TermInMonths values.
8. Interpret JobsSupported zeros in the context of its business meaning.
9. Evaluate extreme values using domain context before any transformation.
10. Use sample-based IQR flags only as investigation indicators.
11. Assess numerical feature distributions across programs and approval-year cohorts before final feature engineering.
12. Preserve original source records and document any future transformations separately.

### 24.10 Final Conclusion

The numerical distribution investigation was completed successfully across all six source datasets.

The findings demonstrate differences in numerical distributions, historical availability, missingness, zero values, negative values and extreme observations across the 7(a) and 504 programs.

No source records were deleted, capped, transformed or imputed during this investigation.

The findings will be used as evidence for subsequent feature engineering, preprocessing and program-specific modelling decisions.

**Status: Investigation completed. Numerical data-quality decisions documented; feature-level preprocessing decisions remain pending.**
## 25. DQ-009: Negative Gross Approval in Historical 7(a) Record

**Investigation ID:** DQ-009
**Status:** Investigated – Unresolved
**Dataset:** 7(a) FY1991–1999
**Source file:** `FOIA_7a_FY1991_FY1999_asof_260930.csv`
**Source row number:** 122762

### 25.1 Observation

One record contains negative financial approval values.

| Field | Observed Value |
|---|---:|
| GrossApproval | -120,000 |
| SBAGuaranteedApproval | -96,000 |
| LoanStatus | PIF |
| GrossChargeOffAmount | 0 |
| ApprovalFY | 1995 |

The record belongs to JOY ONE HOUR CLEANERS, Palatine, Illinois. Its approval date is 1995-01-30 and its paid-in-full date is 2005-05-31.

### 25.2 Investigation Findings

- Exactly one negative GrossApproval record was identified in the 7(a) FY1991–1999 dataset.
- Both GrossApproval and SBAGuaranteedApproval contain negative values.
- The record is marked PIF.
- GrossChargeOffAmount is zero.
- No ChargeOffDate is reported.
- The preprocessing engine successfully parsed and preserved the negative numerical values.
- Numeric parsing success does not establish business validity.
- The record was not identified as an exact duplicate.

### 25.3 Investigation Method

The investigation included:

1. Scanning the complete 7(a) FY1991–1999 interim dataset.
2. Identifying records with GrossApproval below zero.
3. Inspecting the original and parsed financial values.
4. Reviewing the loan status and relevant outcome fields.
5. Verifying the source file and source row reference.

Exactly one matching record was identified.

### 25.4 Data Quality Decision

1. Preserve the original source record and corresponding interim record.
2. Do not convert negative values to positive values or zero.
3. Do not automatically delete the record.
4. Exclude non-positive approval values from analyses that explicitly require positive loan amounts, while reporting the number of excluded records.
5. Retain the record for further investigation if authoritative historical SBA documentation becomes available.
6. Keep the original source values available for traceability and reproducibility.

### 25.5 Limitation

The available record does not establish why the approval values are negative.

It may represent a historical reporting convention, adjustment, or source-data anomaly. However, none of these explanations can be confirmed using the available fields alone.

Therefore, the record is classified as an **unresolved historical financial anomaly**, not a confirmed source-data error.

### 25.6 Validation Evidence

Investigation report:

`10_Reports/analytics/eda_negative_gross_approval_records.csv`

The report contains the identified record and its associated source and quality metadata.

### 25.7 Final Conclusion

The negative Gross Approval investigation was completed successfully.

One historical 7(a) record with GrossApproval of -120,000 and SBAGuaranteedApproval of -96,000 was identified and inspected.

The original values remain unchanged. No record deletion, value correction, or automatic imputation was performed.

**DQ-009 Status:** Investigation completed; anomaly treatment documented; underlying cause unresolved.
