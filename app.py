"""
Flask application — Plagiarism Detector API
Routes:
  POST /analyze  — upload PDF/DOCX, get per-sentence similarity scores
  POST /suggest  — pass a sentence, get a rewrite suggestion
"""

import os
import tempfile
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

from plagiarism_engine import analyze_document
from suggestion_engine import get_suggestion

app = Flask(__name__)
CORS(app)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}
MAX_FILE_SIZE_MB = 20


def allowed_file(filename: str) -> bool:
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "Empty file upload."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Only PDF and Word (.docx) files are supported."}), 400

    # Save to temp file for processing
    suffix = os.path.splitext(file.filename)[1].lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        result = analyze_document(tmp_path, file.filename)
        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": str(e)}), 422
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.route("/suggest", methods=["POST"])
def suggest():
    data = request.get_json(silent=True) or {}
    sentence = data.get("sentence", "").strip()
    if not sentence:
        return jsonify({"error": "No sentence provided."}), 400

    try:
        suggestion = get_suggestion(sentence)
        return jsonify({"suggestion": suggestion})
    except Exception as e:
        return jsonify({"error": f"Suggestion failed: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5005)
