
"""Central configuration for the RISKVERSE AI platform."""

from pathlib import Path


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = PROJECT_ROOT / "02_Data"

ORIGINAL_DATA_DIR = DATA_DIR / "01_Original" / "credit_risk"
RAW_DATA_DIR = DATA_DIR / "02_Raw"
INTERIM_DATA_DIR = DATA_DIR / "03_Interim"
PROCESSED_DATA_DIR = DATA_DIR / "04_Processed"
EXTERNAL_DATA_DIR = DATA_DIR / "05_External"
METADATA_DIR = DATA_DIR / "metadata"


# --------------------------------------------------
# SOURCE DATASET FILES
# --------------------------------------------------

DATASET_FILES = {
    "504_FY1991_2009": (
        "FOIA_504_FY1991_FY2009_asof_260930.csv"
    ),
    "504_FY2010_PRESENT": (
        "FOIA_504_FY2010_Present_asof_260930.csv"
    ),
    "7A_FY1991_1999": (
        "FOIA_7a_FY1991_FY1999_asof_260930.csv"
    ),
    "7A_FY2000_2009": (
        "FOIA_7a_FY2000_FY2009_asof_260930.csv"
    ),
    "7A_FY2010_2019": (
        "FOIA_7a_FY2010_FY2019_asof_260930.csv"
    ),
    "7A_FY2020_PRESENT": (
        "FOIA_7a_FY2020_Present_asof_260930.csv"
    ),
}


# --------------------------------------------------
# DATA READING CONFIGURATION
# --------------------------------------------------

CSV_ENCODING = "utf-8-sig"
CSV_DELIMITER = ","

EXPECTED_DATASET_COUNT = 6

EXPECTED_PROGRAMS = {
    "7A",
    "504",
}

SUPPORTED_FILE_FORMATS = {
    ".csv",
    ".xlsx",
}


# --------------------------------------------------
# DATA QUALITY CONFIGURATION
# --------------------------------------------------

REQUIRED_COMMON_COLUMNS = {
    "AsOfDate",
    "Program",
    "ApprovalDate",
    "ApprovalFY",
    "GrossApproval",
    "LoanStatus",
}

OUTCOME_COLUMNS = {
    "LoanStatus",
    "PaidInFullDate",
    "ChargeOffDate",
    "GrossChargeOffAmount",
}

# These fields must not be used as predictors
# in a pre-approval credit risk model.
POST_OUTCOME_COLUMNS = {
    "PaidInFullDate",
    "ChargeOffDate",
    "GrossChargeOffAmount",
}


# --------------------------------------------------
# APPLICATION METADATA
# --------------------------------------------------

PROJECT_NAME = "RISKVERSE AI"

PROJECT_VERSION = "1.0.0"

DATA_SOURCE = (
    "U.S. Small Business Administration "
    "7(a) and 504 FOIA Loan Dataset"
)

DATA_SNAPSHOT = "2026-09-30"
