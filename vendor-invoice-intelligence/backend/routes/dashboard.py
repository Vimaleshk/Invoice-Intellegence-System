"""
/  →  Serve the main dashboard HTML.
"""
from flask import Blueprint, render_template, send_from_directory
import os

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    return render_template("index.html")


@dashboard_bp.route("/health")
def health():
    return {"status": "ok", "service": "Vendor Invoice Intelligence API"}
