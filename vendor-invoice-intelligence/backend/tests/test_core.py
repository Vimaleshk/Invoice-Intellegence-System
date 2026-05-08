"""
Unit tests for preprocessing, OCR parsing, and ML engine.
Run: python -m pytest backend/tests/ -v
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import pandas as pd
import numpy as np
from utils.preprocessing import normalize_date, normalize_currency, preprocess_dataframe
from utils.ocr_utils import parse_invoice_fields
from utils.ml_engine import detect_anomalies, vendor_spend_summary, monthly_totals


# ─── Preprocessing Tests ─────────────────────────────────────────────────────

class TestNormalizeDate:
    def test_iso_format(self):
        assert normalize_date("2024-06-15") == "2024-06-15"

    def test_slash_format(self):
        result = normalize_date("06/15/2024")
        assert result == "2024-06-15"

    def test_none_input(self):
        assert normalize_date(None) is None

    def test_empty_string(self):
        assert normalize_date("") is None


class TestNormalizeCurrency:
    def test_plain_number(self):
        assert normalize_currency("1234.56") == 1234.56

    def test_dollar_sign(self):
        assert normalize_currency("$1,234.56") == 1234.56

    def test_none(self):
        assert normalize_currency(None) is None

    def test_integer(self):
        assert normalize_currency(500) == 500.0


class TestPreprocessDataframe:
    def _sample_df(self):
        return pd.DataFrame([
            {"invoice_id": "INV-001", "vendor": "Acme", "total_amount": 1000.0,
             "issue_date": "2024-01-15", "status": "Paid"},
            {"invoice_id": "INV-002", "vendor": None, "total_amount": None,
             "issue_date": "bad-date", "status": "Pending"},
            {"invoice_id": "INV-001", "vendor": "Acme", "total_amount": 1000.0,
             "issue_date": "2024-01-15", "status": "Paid"},  # duplicate
        ])

    def test_removes_duplicates(self):
        df, dupes = preprocess_dataframe(self._sample_df())
        assert dupes == 1
        assert len(df) == 2

    def test_fills_missing_vendor(self):
        df, _ = preprocess_dataframe(self._sample_df())
        assert "Unknown" in df["vendor"].values or df["vendor"].notna().all()

    def test_returns_dataframe(self):
        df, _ = preprocess_dataframe(self._sample_df())
        assert isinstance(df, pd.DataFrame)


# ─── OCR Parsing Tests ────────────────────────────────────────────────────────

class TestParseInvoiceFields:
    def test_extracts_invoice_id(self):
        text = "Invoice INV-55123\nDate: 2024-03-01\nTotal: $4,500.00"
        fields = parse_invoice_fields(text)
        assert fields["invoice_id"] is not None

    def test_extracts_amount(self):
        text = "Amount Due: $2,350.75\nPlease pay by 2024-04-15"
        fields = parse_invoice_fields(text)
        assert fields["total_amount"] == 2350.75

    def test_extracts_date(self):
        text = "Invoice Date: 2024-01-20\nDue Date: 2024-02-20"
        fields = parse_invoice_fields(text)
        assert fields["issue_date"] == "2024-01-20"

    def test_empty_text(self):
        fields = parse_invoice_fields("")
        assert isinstance(fields, dict)


# ─── ML Engine Tests ──────────────────────────────────────────────────────────

class TestDetectAnomalies:
    def _sample_df(self):
        np.random.seed(0)
        amounts = np.random.normal(1000, 200, 50).tolist() + [50000.0]
        return pd.DataFrame({
            "invoice_id": [f"INV-{i}" for i in range(51)],
            "total_amount": amounts,
            "payment_terms": [30] * 51
        })

    def test_adds_anomaly_columns(self):
        df = self._sample_df()
        result = detect_anomalies(df)
        assert "anomaly_flag" in result.columns
        assert "anomaly_score" in result.columns

    def test_detects_large_outlier(self):
        df = self._sample_df()
        result = detect_anomalies(df)
        # The 50000 invoice should be flagged
        outlier_row = result[result["total_amount"] == 50000.0]
        assert outlier_row["anomaly_flag"].values[0] == True

    def test_small_df(self):
        df = pd.DataFrame({"total_amount": [100, 200]})
        result = detect_anomalies(df)
        assert "anomaly_flag" in result.columns


class TestVendorSpend:
    def test_returns_list(self):
        df = pd.DataFrame({
            "vendor": ["A", "B", "A"],
            "total_amount": [100.0, 200.0, 300.0]
        })
        result = vendor_spend_summary(df)
        assert isinstance(result, list)
        assert len(result) == 2

    def test_sorted_descending(self):
        df = pd.DataFrame({
            "vendor": ["A", "B", "A"],
            "total_amount": [100.0, 500.0, 100.0]
        })
        result = vendor_spend_summary(df)
        # B=500 total, A=200 total → B should be first
        assert result[0]["vendor"] == "B"
        assert result[0]["total_spend"] >= result[1]["total_spend"]


class TestMonthlyTotals:
    def test_groups_by_month(self):
        df = pd.DataFrame({
            "issue_date": ["2024-01-10", "2024-01-20", "2024-02-05"],
            "total_amount": [100.0, 200.0, 300.0]
        })
        result = monthly_totals(df)
        assert len(result) == 2
        months = [r["month"] for r in result]
        assert "2024-01" in months


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
