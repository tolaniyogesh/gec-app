"""OWNER: Member 2. Flask app: serves the frontend and exposes POST /correct."""
import os
from pathlib import Path

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from engine import EngineUnavailable, correct_sentence, warm_up
from preprocess import split_sentences

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")

MAX_CHARS = 5000


@app.errorhandler(HTTPException)
def handle_http_error(e):
    """Return Flask's own HTTP errors, such as 404 and 405, as JSON instead of HTML.

    Args:
        e: The HTTPException raised by Flask.

    Returns:
        The original response (same status and headers) with an {"error": "..."} body.
    """
    response = e.get_response()
    response.data = jsonify(error=e.description).data
    response.content_type = "application/json"
    return response


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    """Return any unhandled error, such as a spaCy or torch failure, as JSON.

    The traceback goes to the server log only, so internal details are not sent
    to the browser.

    Args:
        e: The exception that was not handled by the route.

    Returns:
        500 with a general {"error": "..."} message.
    """
    app.logger.error("Unexpected error", exc_info=e)
    return jsonify(error="Something went wrong on the server. Please try again."), 500


@app.get("/")
def index():
    """Serve the single-page frontend.

    Returns:
        The contents of frontend/index.html.
    """
    return app.send_static_file("index.html")


@app.post("/correct")
def correct():
    """Check the grammar of the submitted text (POST /correct).

    Expects a JSON body {"text": "..."}. The text is split into sentences and each
    sentence is corrected separately. The response format is in docs/CONTRACT.md.

    Returns:
        200 with {"results": [...]}, one item per sentence.
        400 if the body is not valid JSON, "text" is not a string, or it is empty.
        413 if the text is longer than MAX_CHARS.
        503 if the NLP models could not be loaded.
        500 for any other failure (see handle_unexpected_error).
    """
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
    app.run(port=int(os.environ.get("PORT", 5000)))
