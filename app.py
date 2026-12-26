from flask import Flask, render_template, request, jsonify, send_file

from checker import analyze
from docx_utils import extract_paragraphs, build_docx

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    text = (request.get_json(silent=True) or {}).get("text", "")
    if not text.strip():
        return jsonify(error="Please enter some text."), 400
    paragraphs = text.replace("\r\n", "\n").split("\n")
    try:
        errors = analyze(paragraphs)
    except Exception as exc:
        app.logger.exception("Analysis failed")
        return jsonify(error=f"Analysis failed: {exc}"), 500
    return jsonify(paragraphs=paragraphs, errors=errors)


@app.post("/api/upload")
def api_upload():
    file = request.files.get("file")
    if not file or not file.filename.lower().endswith(".docx"):
        return jsonify(error="Please choose a .docx file."), 400
    try:
        paragraphs = extract_paragraphs(file)
    except Exception:
        return jsonify(error="This file could not be read as a .docx document."), 400
    return jsonify(text="\n".join(paragraphs))


@app.post("/api/download")
def api_download():
    paragraphs = (request.get_json(silent=True) or {}).get("paragraphs", [])
    return send_file(
        build_docx(paragraphs),
        as_attachment=True,
        download_name="corrected.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


if __name__ == "__main__":
    app.run(debug=False)
