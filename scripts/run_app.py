
import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pipeline

FRONTEND_FOLDER = ROOT / "frontend" / "dist" / "frontend" / "browser"
app = Flask(__name__, static_folder=None)


@app.get("/api/reports")
def reports():
    return jsonify(pipeline.all_reports())



@app.post("/api/upload")
def upload():

    saved_names = []

    for uploaded_file in request.files.getlist("pdf"):

        file_name = secure_filename(uploaded_file.filename)

        if file_name.lower().endswith(".pdf"):
            uploaded_file.save(pipeline.REPORTS_DIR / file_name)
            saved_names.append(file_name)

    return jsonify(saved_names)


@app.get("/", defaults={"path": ""})
@app.get("/<path:path>")
def frontend(path):

    if path and (FRONTEND_FOLDER / path).is_file():
        return send_from_directory(FRONTEND_FOLDER, path)

    return send_from_directory(FRONTEND_FOLDER, "index.html")


if __name__ == "__main__":
    app.run(port=5000)

