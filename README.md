# VendorIQ — Vendor Invoice Intelligence System

A full-stack AI/ML application for automated invoice data extraction, anomaly detection,
fraud classification, payment delay prediction, and interactive dashboard visualization.

---

## Architecture

```
vendor-invoice-intelligence/
├── backend/
│   ├── app.py                  # Flask app factory
│   ├── routes/
│   │   ├── upload.py           # POST /upload
│   │   ├── extract.py          # POST /extract, /extract/demo
│   │   ├── analyze.py          # GET /analyze, /analyze/invoices
│   │   └── dashboard.py        # GET /  (serves HTML)
│   ├── models/
│   │   └── data_store.py       # In-memory DB (swap for MySQL/MongoDB)
│   ├── utils/
│   │   ├── preprocessing.py    # Normalize dates, currency, dedup
│   │   ├── ml_engine.py        # IsolationForest, RF, LinearRegression
│   │   └── ocr_utils.py        # EasyOCR / Tesseract / pdfplumber
│   └── tests/
│       └── test_core.py        # 21 unit tests (pytest)
├── frontend/
│   ├── templates/index.html    # Single-page dashboard
│   └── static/
│       ├── css/dashboard.css
│       └── js/dashboard.js
├── data/
│   ├── generate_synthetic.py   # Faker-based dataset generator
│   ├── synthetic/invoices.csv  # 200 synthetic invoices
│   └── raw/                    # User-uploaded files
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## Quick Start

```bash
# 1. Clone and set up
git clone <repo>
cd vendor-invoice-intelligence
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Generate synthetic data
python data/generate_synthetic.py

# 3. Run backend
cd backend && python app.py

# 4. Open browser
open http://localhost:5000
```

---

## API Endpoints

| Method | Endpoint            | Description                              |
|--------|---------------------|------------------------------------------|
| POST   | `/upload`           | Upload CSV/JSON/PDF/image                |
| POST   | `/extract`          | OCR + parse uploaded file                |
| POST   | `/extract/demo`     | Load 200-invoice synthetic dataset       |
| GET    | `/analyze`          | Full EDA + ML analysis                   |
| GET    | `/analyze/invoices` | Paginated invoice list with filters      |
| GET    | `/health`           | Health check                             |

---

## ML Models

| Model              | Algorithm         | Task                          |
|--------------------|-------------------|-------------------------------|
| Anomaly Detection  | IsolationForest   | Detect unusual invoice amounts|
| Fraud Classification| RandomForest     | Flag fraudulent/duplicate     |
| Delay Prediction   | LinearRegression  | Predict payment delay (days)  |

---

## Running Tests

```bash
python -m pytest backend/tests/test_core.py -v
```

21 tests covering:
- Date/currency normalization
- DataFrame preprocessing & deduplication
- OCR field extraction (regex)
- Anomaly detection (IsolationForest)
- Vendor spend aggregation
- Monthly totals grouping

---

## Docker Deployment

```bash
docker compose up --build
```

---

## Extending to Production

- **Database**: Replace `models/data_store.py` with SQLAlchemy (MySQL) or PyMongo
- **OCR**: `pip install easyocr pdfplumber` — already integrated in `ocr_utils.py`
- **Auth**: Add Flask-Login or JWT middleware
- **Scale**: Use Celery + Redis for async OCR/ML jobs on large batches
- **Cloud**: Heroku (`Procfile`), AWS ECS, or GCP Cloud Run ready with Dockerfile
