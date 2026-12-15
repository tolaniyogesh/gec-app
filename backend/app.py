"""OWNER: Member 2. Flask app: serves the frontend and exposes POST /correct."""
from pathlib import Path

from flask import Flask, jsonify, request

from engine import correct_sentence
from preprocess import split_sentences

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")

MAX_CHARS = 5000


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/correct")
def correct():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify(error="Body must be JSON: {\"text\": \"...\"}"), 400
    text = data["text"].strip()
    if not text:
        return jsonify(error="Input text is empty."), 400
    if len(text) > MAX_CHARS:
        return jsonify(error=f"Input too long (max {MAX_CHARS} characters)."), 413

    results = [correct_sentence(s) for s in split_sentences(text)]
    return jsonify(results=results)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
