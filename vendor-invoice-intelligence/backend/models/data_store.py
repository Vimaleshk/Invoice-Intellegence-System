"""
In-memory data store simulating a database.
In production, replace with SQLAlchemy (MySQL) or PyMongo (MongoDB).
"""
import json
import os
import pandas as pd

DATA_PATH = os.path.join(os.path.dirname(__file__), "../../data/synthetic/invoices.json")

_store = {"invoices": []}

def load_default_data():
    global _store
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH) as f:
            _store["invoices"] = json.load(f)
    return len(_store["invoices"])

def get_all_invoices():
    return _store["invoices"]

def get_invoice_df():
    return pd.DataFrame(_store["invoices"])

def upsert_invoices(records: list):
    existing_ids = {inv["invoice_id"] for inv in _store["invoices"]}
    added = 0
    for r in records:
        if r["invoice_id"] not in existing_ids:
            _store["invoices"].append(r)
            existing_ids.add(r["invoice_id"])
            added += 1
    return added

def clear_invoices():
    _store["invoices"] = []

# Auto-load on import
load_default_data()
