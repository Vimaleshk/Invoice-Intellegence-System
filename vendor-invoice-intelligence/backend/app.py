from flask import Flask
from flask_cors import CORS
import os

def create_app():
    app = Flask(__name__, template_folder="../frontend/templates",
                static_folder="../frontend/static")
    app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "../data/raw")
    app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB
    app.config["SECRET_KEY"] = "vendor-intelligence-2025"

    CORS(app)

    # Register blueprints
    from routes.upload import upload_bp
    from routes.extract import extract_bp
    from routes.analyze import analyze_bp
    from routes.dashboard import dashboard_bp

    app.register_blueprint(upload_bp)
    app.register_blueprint(extract_bp)
    app.register_blueprint(analyze_bp)
    app.register_blueprint(dashboard_bp)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
