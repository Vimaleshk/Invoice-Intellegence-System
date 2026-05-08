import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import json

fake = Faker()
random.seed(42)
np.random.seed(42)

VENDORS = [
    "Apex Solutions Ltd", "BlueStar Technologies", "CloudMatrix Inc",
    "DataVault Systems", "EchoTech Services", "FlowDynamics Corp",
    "GlobalSync Partners", "HorizonSoft", "InnovatePro Ltd", "JetStream Analytics"
]

CATEGORIES = ["Software", "Hardware", "Services", "Consulting", "Maintenance", "Licensing"]
STATUSES = ["Paid", "Pending", "Overdue", "Disputed"]
PAYMENT_TERMS = [15, 30, 45, 60, 90]

def generate_invoices(n=200):
    invoices = []
    used_ids = set()

    for i in range(n):
        vendor = random.choice(VENDORS)
        category = random.choice(CATEGORIES)
        issue_date = fake.date_between(start_date="-18m", end_date="today")
        payment_terms = random.choice(PAYMENT_TERMS)
        due_date = issue_date + timedelta(days=payment_terms)

        # Base amount by vendor tier
        vendor_idx = VENDORS.index(vendor)
        base_amount = (vendor_idx + 1) * random.uniform(500, 5000)

        # Add anomalies (5% of invoices)
        is_anomaly = random.random() < 0.05
        is_duplicate = random.random() < 0.03

        if is_anomaly:
            base_amount *= random.uniform(8, 15)

        amount = round(base_amount, 2)
        tax_rate = random.choice([0.05, 0.08, 0.10, 0.12, 0.18])
        tax_amount = round(amount * tax_rate, 2)
        total_amount = round(amount + tax_amount, 2)

        # Invoice ID
        invoice_id = f"INV-{random.randint(10000, 99999)}"
        if is_duplicate and invoices:
            invoice_id = random.choice(invoices)["invoice_id"]
        while invoice_id in used_ids and not is_duplicate:
            invoice_id = f"INV-{random.randint(10000, 99999)}"
        used_ids.add(invoice_id)

        status = random.choice(STATUSES)
        paid_date = None
        payment_delay = None
        if status == "Paid":
            delay = random.randint(-5, payment_terms + 30)
            paid_date = (due_date + timedelta(days=delay)).isoformat()
            payment_delay = delay

        invoices.append({
            "invoice_id": invoice_id,
            "vendor": vendor,
            "category": category,
            "issue_date": issue_date.isoformat(),
            "due_date": due_date.isoformat(),
            "paid_date": paid_date,
            "payment_terms": payment_terms,
            "amount": amount,
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "currency": "USD",
            "status": status,
            "payment_delay": payment_delay,
            "is_anomaly": is_anomaly,
            "is_duplicate": is_duplicate,
            "description": f"{category} services from {vendor}",
            "po_number": f"PO-{random.randint(1000, 9999)}",
        })

    return invoices

if __name__ == "__main__":
    data = generate_invoices(200)
    df = pd.DataFrame(data)
    df.to_csv("synthetic/invoices.csv", index=False)
    df.to_json("synthetic/invoices.json", orient="records", indent=2)
    print(f"Generated {len(df)} invoices")
    print(df.head())
    print(f"\nAnomalies: {df['is_anomaly'].sum()}")
    print(f"Duplicates: {df['is_duplicate'].sum()}")
    print(f"Vendors: {df['vendor'].nunique()}")
