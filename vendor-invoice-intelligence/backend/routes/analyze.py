"""
/analyze  →  Run EDA, anomaly detection, classification, regression.
"""
from flask import Blueprint, request, jsonify
from models.data_store import get_invoice_df
from utils.ml_engine import (
    detect_anomalies, classify_fraud, predict_payment_delays,
    vendor_spend_summary, monthly_totals, category_breakdown, status_distribution
)
from utils.preprocessing import preprocess_dataframe
import numpy as np

analyze_bp = Blueprint("analyze", __name__)


def _safe(obj):
    """Make objects JSON-serializable."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj


def _sanitize(obj):
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize(i) for i in obj]
    return _safe(obj)


@analyze_bp.route("/analyze", methods=["GET"])
def analyze():
    df_raw = get_invoice_df()
    if df_raw.empty:
        return jsonify({"error": "No data in store. Upload and extract invoices first."}), 400

    df, dupes_removed = preprocess_dataframe(df_raw)

    # EDA
    vendor_spend = vendor_spend_summary(df)
    monthly = monthly_totals(df)
    categories = category_breakdown(df)
    statuses = status_distribution(df)

    # Anomaly detection
    df_anomaly = detect_anomalies(df)
    anomalies = df_anomaly[df_anomaly["anomaly_flag"] == True][
        ["invoice_id", "vendor", "total_amount", "anomaly_score"]
    ].to_dict(orient="records")

    # ML models
    fraud_result = classify_fraud(df_anomaly)
    delay_result = predict_payment_delays(df)

    # Summary stats
    summary = {
        "total_invoices": int(len(df)),
        "total_spend": round(float(df["total_amount"].sum()), 2),
        "avg_invoice_value": round(float(df["total_amount"].mean()), 2),
        "max_invoice_value": round(float(df["total_amount"].max()), 2),
        "unique_vendors": int(df["vendor"].nunique()),
        "duplicates_removed": int(dupes_removed),
        "anomalies_detected": int(len(anomalies)),
    }

    return jsonify(_sanitize({
        "summary": summary,
        "vendor_spend": vendor_spend,
        "monthly_totals": monthly,
        "category_breakdown": categories,
        "status_distribution": statuses,
        "anomalies": anomalies[:20],
        "fraud_model": fraud_result,
        "delay_model": delay_result,
    }))


@analyze_bp.route("/analyze/invoices", methods=["GET"])
def get_invoices():
    """Return paginated invoice list."""
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    vendor_filter = request.args.get("vendor", "")
    status_filter = request.args.get("status", "")

    df = get_invoice_df()
    if df.empty:
        return jsonify({"invoices": [], "total": 0, "page": page})

    if vendor_filter:
        df = df[df["vendor"].str.contains(vendor_filter, case=False, na=False)]
    if status_filter:
        df = df[df["status"].str.lower() == status_filter.lower()]

    total = len(df)
    start = (page - 1) * per_page
    end = start + per_page
    page_df = df.iloc[start:end]

    records = []
    for r in page_df.to_dict(orient="records"):
        records.append(_sanitize(r))

    return jsonify({
        "invoices": records,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page
    })
