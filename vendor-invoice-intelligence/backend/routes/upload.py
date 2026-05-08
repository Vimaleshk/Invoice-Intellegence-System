"""
/upload  →  Accept CSV, JSON, PDF, or image invoice files.
"""
import os
import uuid
from flask import Blueprint, request, jsonify, current_app

upload_bp = Blueprint("upload", __name__)

ALLOWED_EXTENSIONS = {"csv", "json", "pdf", "png", "jpg", "jpeg", "tiff"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file part in request"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"Unsupported file type. Allowed: {ALLOWED_EXTENSIONS}"}), 400

    ext = file.filename.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)
    save_path = os.path.join(upload_folder, unique_name)
    file.save(save_path)

    return jsonify({
        "success": True,
        "filename": unique_name,
        "original_name": file.filename,
        "path": save_path,
        "type": ext,
        "message": f"File uploaded successfully. Use /extract to process it."
    })


@upload_bp.route("/upload/status", methods=["GET"])
def upload_status():
    folder = current_app.config["UPLOAD_FOLDER"]
    if not os.path.exists(folder):
        return jsonify({"files": [], "count": 0})
    files = os.listdir(folder)
    return jsonify({"files": files, "count": len(files)})
