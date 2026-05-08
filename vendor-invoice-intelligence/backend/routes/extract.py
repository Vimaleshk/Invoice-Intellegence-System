"""
/extract  →  Run OCR + parsing on uploaded files and ingest into store.
"""
import os
import json
import pandas as pd
from flask import Blueprint, request, jsonify, current_app
from utils.preprocessing import preprocess_dataframe, parse_csv_upload
from utils.ocr_utils import extract_text_from_image, parse_invoice_fields, extract_from_pdf
from models.data_store import upsert_invoices, get_all_invoices
import uuid

extract_bp = Blueprint("extract", __name__)


def _make_record(fields: dict) -> dict:
    return {
        "invoice_id": fields.get("invoice_id") or f"INV-{uuid.uuid4().hex[:6].upper()}",
        "vendor": fields.get("vendor") or "Unknown",
        "category": "Services",
        "issue_date": fields.get("issue_date"),
        "due_date": fields.get("due_date"),
        "paid_date": None,
        "payment_terms": 30,
        "amount": fields.get("total_amount") or 0,
        "tax_rate": 0.10,
        "tax_amount": round((fields.get("total_amount") or 0) * 0.10, 2),
        "total_amount": fields.get("total_amount") or 0,
        "currency": "USD",
        "status": "Pending",
        "payment_delay": None,
        "is_anomaly": False,
        "is_duplicate": False,
        "description": "Extracted via OCR",
        "po_number": "N/A",
    }


@extract_bp.route("/extract", methods=["POST"])
def extract():
    data = request.get_json(silent=True) or {}
    filename = data.get("filename")

    if not filename:
        return jsonify({"error": "Provide 'filename' from /upload response"}), 400

    filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found. Upload it first."}), 404

    ext = filename.rsplit(".", 1)[1].lower()
    records = []
    extraction_method = ""

    try:
        if ext == "csv":
            df_raw = parse_csv_upload(filepath)
            df, dupes = preprocess_dataframe(df_raw)
            records = df.to_dict(orient="records")
            extraction_method = "CSV/pandas"

        elif ext == "json":
            with open(filepath) as f:
                raw = json.load(f)
            df_raw = pd.DataFrame(raw if isinstance(raw, list) else [raw])
            df, dupes = preprocess_dataframe(df_raw)
            records = df.to_dict(orient="records")
            extraction_method = "JSON/pandas"

        elif ext == "pdf":
            text = extract_from_pdf(filepath)
            fields = parse_invoice_fields(text)
            records = [_make_record(fields)]
            extraction_method = "PDF/OCR"

        elif ext in ("png", "jpg", "jpeg", "tiff"):
            text = extract_text_from_image(filepath)
            fields = parse_invoice_fields(text)
            records = [_make_record(fields)]
            extraction_method = "Image/OCR"

        else:
            return jsonify({"error": f"Unsupported type: {ext}"}), 400

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    # Normalize records for JSON serialization
    for r in records:
        for k, v in r.items():
            if hasattr(v, "isoformat"):
                r[k] = v.isoformat()
            elif hasattr(v, "item"):
                r[k] = v.item()

    added = upsert_invoices(records)

    return jsonify({
        "success": True,
        "extraction_method": extraction_method,
        "records_extracted": len(records),
        "records_added": added,
        "total_in_store": len(get_all_invoices()),
        "sample": records[:3]
    })


@extract_bp.route("/extract/demo", methods=["POST"])
def extract_demo():
    """Load the synthetic dataset into the store."""
    from models.data_store import load_default_data
    count = load_default_data()
    return jsonify({"success": True, "loaded": count, "message": "Synthetic dataset loaded."})
