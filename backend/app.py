"""OWNER: Member 2. Flask app: serves the frontend and exposes POST /correct."""
import os
from pathlib import Path

from flask import Flask, jsonify, request

from engine import EngineUnavailable, correct_sentence, warm_up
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

    try:
        results = [correct_sentence(s) for s in split_sentences(text)]
    except EngineUnavailable as e:
        app.logger.exception("NLP engine unavailable")
        return jsonify(error=f"Grammar engine unavailable: {e}"), 503
    return jsonify(results=results)


if __name__ == "__main__":
    print("Loading NLP models (the first run downloads about 250 MB)...", flush=True)
    warm_up()
    # macOS AirPlay Receiver also uses port 5000: run with PORT=5001 if it is taken
    app.run(port=int(os.environ.get("PORT", 5000)))
