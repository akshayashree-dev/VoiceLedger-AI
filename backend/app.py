"""Flask application and JSON API for VoiceLedger AI."""

from http import HTTPStatus

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from backend import analytics
from backend.database import init_db
from backend.fallback_parser import parse_transaction_text
from backend.gemini_client import get_status
from backend.schemas import validate_transaction
from backend.transaction_service import (
    create_transaction,
    delete_transaction,
    get_transaction,
    list_transactions,
    update_transaction,
)


app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static",
)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
init_db()


def _error(message, hint, status_code):
    return jsonify({"error": message, "hint": hint}), status_code


def _validation_details(error):
    return "; ".join(
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
        for item in error.errors()
    )


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "engine": "local_fallback", "ai": get_status()})


@app.post("/api/parse")
def parse_text():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    result = parse_transaction_text(text)
    if not result["success"]:
        return jsonify(result), 400
    if payload.get("auto_save") is True:
        result["saved"] = [
            create_transaction(validate_transaction(transaction))
            for transaction in result["transactions"]
        ]
    return jsonify(result)


@app.route("/api/transactions", methods=["GET", "POST"])
def transactions():
    if request.method == "POST":
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return _error("Invalid JSON body.", "Send a JSON object with transaction fields.", 400)
        try:
            transaction = create_transaction(validate_transaction(payload))
        except ValidationError as error:
            return _error("Transaction validation failed.", _validation_details(error), 400)
        return jsonify({"transaction": transaction}), 201

    try:
        limit = min(max(int(request.args.get("limit", 200)), 1), 500)
        offset = max(int(request.args.get("offset", 0)), 0)
    except ValueError:
        return _error("Invalid pagination.", "Use integer limit and offset values.", 400)
    transaction_type = request.args.get("type")
    if transaction_type not in (None, "income", "expense"):
        return _error("Invalid transaction type.", "Use income or expense.", 400)
    return jsonify(
        {"transactions": list_transactions(limit, offset, transaction_type)}
    )


@app.get("/api/transactions/<int:tx_id>")
def transaction_detail(tx_id):
    transaction = get_transaction(tx_id)
    if not transaction:
        return _error("Transaction not found.", "Check the transaction ID and try again.", 404)
    return jsonify({"transaction": transaction})


@app.put("/api/transactions/<int:tx_id>")
def edit_transaction(tx_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("Invalid JSON body.", "Send all transaction fields as a JSON object.", 400)
    try:
        transaction = update_transaction(tx_id, validate_transaction(payload))
    except ValidationError as error:
        return _error("Transaction validation failed.", _validation_details(error), 400)
    if not transaction:
        return _error("Transaction not found.", "Check the transaction ID and try again.", 404)
    return jsonify({"transaction": transaction})


@app.delete("/api/transactions/<int:tx_id>")
def remove_transaction(tx_id):
    if not delete_transaction(tx_id):
        return _error("Transaction not found.", "It may have already been removed.", 404)
    return jsonify({"deleted": True, "id": tx_id})


@app.get("/api/analytics/summary")
def analytics_summary():
    return jsonify(analytics.summary())


@app.get("/api/analytics/categories")
def analytics_categories():
    return jsonify({"categories": analytics.category_breakdown()})


@app.get("/api/analytics/trends")
def analytics_trends():
    return jsonify({"trends": analytics.monthly_trends()})


@app.errorhandler(400)
def handle_bad_request(error):
    return _error("Bad request.", getattr(error, "description", "Check the request and retry."), 400)


@app.errorhandler(404)
def handle_not_found(error):
    return _error("Not found.", "Check the URL and try again.", 404)


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return _error("Method not allowed.", "Use a supported HTTP method for this endpoint.", 405)


@app.errorhandler(500)
def handle_internal_error(_error_value):
    return _error("Something went wrong.", "Please try again in a moment.", 500)


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return _error(
            HTTPStatus(error.code).phrase,
            "Check the request URL and method.",
            error.code,
        )
    app.logger.exception("Unhandled application error")
    return _error("Something went wrong.", "Please try again in a moment.", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
