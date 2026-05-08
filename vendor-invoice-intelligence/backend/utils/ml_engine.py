"""
ML Engine: anomaly detection, fraud classification, payment delay prediction.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings("ignore")


def _encode_features(df: pd.DataFrame):
    df = df.copy()
    le = LabelEncoder()
    for col in ["vendor", "category", "status", "currency"]:
        if col in df.columns:
            df[col + "_enc"] = le.fit_transform(df[col].astype(str))
    return df


def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Isolation Forest anomaly detection on total_amount.
    Returns df with anomaly_score and anomaly_flag columns.
    """
    if len(df) < 5:
        df["anomaly_score"] = 0.0
        df["anomaly_flag"] = False
        return df

    features = []
    if "total_amount" in df.columns:
        features.append("total_amount")
    if "payment_terms" in df.columns:
        features.append("payment_terms")

    if not features:
        df["anomaly_score"] = 0.0
        df["anomaly_flag"] = False
        return df

    X = df[features].fillna(0).values
    clf = IsolationForest(contamination=0.05, random_state=42)
    preds = clf.fit_predict(X)
    scores = clf.score_samples(X)

    df = df.copy()
    df["anomaly_score"] = np.round(-scores, 4)  # Higher = more anomalous
    df["anomaly_flag"] = preds == -1
    return df


def classify_fraud(df: pd.DataFrame) -> dict:
    """
    Random Forest: classify likely fraudulent/duplicate invoices.
    Uses is_anomaly label if available, otherwise uses anomaly_flag.
    """
    df = df.copy()
    df = _encode_features(df)

    feature_cols = [c for c in ["total_amount", "tax_rate", "payment_terms",
                                 "vendor_enc", "category_enc"] if c in df.columns]

    if len(feature_cols) < 2 or len(df) < 10:
        return {"model": "unavailable", "reason": "insufficient data"}

    label_col = "is_anomaly" if "is_anomaly" in df.columns else "anomaly_flag"
    if label_col not in df.columns:
        return {"model": "unavailable", "reason": "no labels"}

    X = df[feature_cols].fillna(0)
    y = df[label_col].astype(int)

    if y.sum() < 2:
        return {"model": "trained", "fraud_count": 0, "accuracy": 1.0}

    clf = RandomForestClassifier(n_estimators=50, random_state=42)
    clf.fit(X, y)
    preds = clf.predict(X)
    accuracy = (preds == y).mean()
    fraud_indices = list(df.index[preds == 1])

    return {
        "model": "RandomForest",
        "accuracy": round(float(accuracy), 4),
        "fraud_count": int(sum(preds)),
        "fraud_indices": fraud_indices[:20],
        "feature_importance": dict(zip(feature_cols,
                                       [round(float(i), 4) for i in clf.feature_importances_]))
    }


def predict_payment_delays(df: pd.DataFrame) -> dict:
    """
    Linear Regression: predict payment delays from invoice features.
    """
    if "payment_delay" not in df.columns:
        return {"model": "unavailable", "reason": "no payment_delay column"}

    paid = df[df["payment_delay"].notna()].copy()
    if len(paid) < 10:
        return {"model": "unavailable", "reason": "insufficient paid invoices"}

    paid = _encode_features(paid)
    feature_cols = [c for c in ["total_amount", "payment_terms", "vendor_enc", "category_enc"]
                    if c in paid.columns]

    X = paid[feature_cols].fillna(0)
    y = paid["payment_delay"]

    reg = LinearRegression()
    reg.fit(X, y)
    preds = reg.predict(X)
    residuals = y - preds
    rmse = float(np.sqrt((residuals ** 2).mean()))

    return {
        "model": "LinearRegression",
        "rmse_days": round(rmse, 2),
        "avg_delay_days": round(float(y.mean()), 2),
        "coef": dict(zip(feature_cols, [round(float(c), 4) for c in reg.coef_])),
        "intercept": round(float(reg.intercept_), 4)
    }


def vendor_spend_summary(df: pd.DataFrame) -> list:
    if "vendor" not in df.columns or "total_amount" not in df.columns:
        return []
    summary = (df.groupby("vendor")["total_amount"]
               .agg(["sum", "mean", "count"])
               .round(2)
               .reset_index())
    summary.columns = ["vendor", "total_spend", "avg_invoice", "invoice_count"]
    return summary.sort_values("total_spend", ascending=False).to_dict(orient="records")


def monthly_totals(df: pd.DataFrame) -> list:
    if "issue_date" not in df.columns or "total_amount" not in df.columns:
        return []
    df = df.copy()
    df["issue_date"] = pd.to_datetime(df["issue_date"], errors="coerce")
    df["month"] = df["issue_date"].dt.to_period("M").astype(str)
    monthly = (df.groupby("month")["total_amount"]
               .agg(["sum", "count"])
               .reset_index())
    monthly.columns = ["month", "total_amount", "invoice_count"]
    return monthly.sort_values("month").to_dict(orient="records")


def category_breakdown(df: pd.DataFrame) -> list:
    if "category" not in df.columns or "total_amount" not in df.columns:
        return []
    summary = (df.groupby("category")["total_amount"]
               .sum().round(2).reset_index())
    summary.columns = ["category", "total_amount"]
    return summary.sort_values("total_amount", ascending=False).to_dict(orient="records")


def status_distribution(df: pd.DataFrame) -> list:
    if "status" not in df.columns:
        return []
    dist = df["status"].value_counts().reset_index()
    dist.columns = ["status", "count"]
    return dist.to_dict(orient="records")
