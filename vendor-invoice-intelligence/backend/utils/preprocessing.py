"""
Preprocessing utilities: normalize dates, currency, handle missing values, dedup.
"""
import pandas as pd
import numpy as np
import re
from dateutil import parser as date_parser


def normalize_date(val):
    if pd.isna(val) or val in ("", None):
        return None
    try:
        return date_parser.parse(str(val)).strftime("%Y-%m-%d")
    except Exception:
        return None


def normalize_currency(val):
    if pd.isna(val) or val in ("", None):
        return None
    cleaned = re.sub(r"[^\d.]", "", str(val))
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def preprocess_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Normalize date columns
    for col in ["issue_date", "due_date", "paid_date"]:
        if col in df.columns:
            df[col] = df[col].apply(normalize_date)

    # Normalize money columns
    for col in ["amount", "tax_amount", "total_amount"]:
        if col in df.columns:
            df[col] = df[col].apply(normalize_currency)

    # Fill missing numeric values with median
    num_cols = df.select_dtypes(include=[np.number]).columns
    for col in num_cols:
        df[col] = df[col].fillna(df[col].median())

    # Fill missing text values
    for col in ["vendor", "category", "status", "currency"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    # Remove duplicates by invoice_id (keep first)
    if "invoice_id" in df.columns:
        before = len(df)
        df = df.drop_duplicates(subset=["invoice_id"], keep="first")
        dupes_removed = before - len(df)
    else:
        dupes_removed = 0

    # Ensure proper types
    if "issue_date" in df.columns:
        df["issue_date"] = pd.to_datetime(df["issue_date"], errors="coerce")
    if "due_date" in df.columns:
        df["due_date"] = pd.to_datetime(df["due_date"], errors="coerce")

    return df, dupes_removed


def parse_csv_upload(filepath: str) -> pd.DataFrame:
    df = pd.read_csv(filepath)
    # Map common alternate column names
    col_map = {
        "Invoice ID": "invoice_id", "Vendor Name": "vendor",
        "Invoice Date": "issue_date", "Due Date": "due_date",
        "Amount": "total_amount", "Status": "status"
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    return df
