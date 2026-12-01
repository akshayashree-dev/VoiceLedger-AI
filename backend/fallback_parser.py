"""Offline conversational transaction parser for dictated text."""

import re
from datetime import date, timedelta


NUMBER = r"(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:\s*k)?"
AMOUNT_RE = re.compile(
    rf"(?:(?:₹|rs\.?|inr)\s*)?({NUMBER})(?:\s*(?:₹|rs\.?|inr|rupees?))?",
    re.IGNORECASE,
)
DATE_WORDS = {
    "today": 0,
    "yesterday": -1,
    "day before yesterday": -2,
}

INCOME_WORDS = ("received", "earned", "income", "salary", "got paid", "payment from")
EXPENSE_WORDS = ("spent", "paid", "bought", "purchase", "expense", "bill", "ordered")

CATEGORY_RULES = [
    ("Food", ("lunch", "dinner", "breakfast", "coffee", "restaurant", "meal", "snack")),
    ("Groceries", ("grocery", "groceries", "vegetable", "supermarket", "market")),
    ("Utilities", ("electricity", "electric", "water bill", "internet", "phone bill", "gas bill")),
    ("Transport", ("auto", "taxi", "cab", "bus", "train", "fuel", "petrol", "uber", "ride")),
    ("Freelance", ("freelance", "client", "project work", "contract work")),
    ("Salary", ("salary", "paycheck", "monthly pay")),
    ("Shopping", ("shopping", "clothes", "shoes", "bought", "purchase")),
    ("Housing", ("rent", "mortgage", "maintenance")),
    ("Health", ("doctor", "medicine", "pharmacy", "hospital")),
    ("Education", ("course", "tuition", "book", "school", "college")),
]


def _amount_value(raw):
    value = raw.replace(",", "").strip().lower()
    if value.endswith("k"):
        return float(value[:-1]) * 1000
    return float(value)


def _classify(text):
    lowered = text.lower()
    if any(word in lowered for word in INCOME_WORDS):
        return "income"
    return "expense"


def _category_and_description(text, transaction_type):
    lowered = text.lower()
    for category, keywords in CATEGORY_RULES:
        if any(keyword in lowered for keyword in keywords):
            if category == "Shopping" and "grocer" in lowered:
                return "Groceries", "Groceries"
            matched = next((keyword for keyword in keywords if keyword in lowered), keywords[0])
            if category == "Freelance":
                return category, "Freelance work"
            if category == "Salary":
                return category, "Salary"
            return category, matched.title()
    if transaction_type == "income":
        return "Other Income", _clean_description(text) or "Income"
    return "Other", _clean_description(text) or "Expense"


def _clean_description(text):
    value = text.strip(" ,.;!?")
    value = re.sub(r"(?i)\b(i\s+)?(spent|paid|bought|received|earned|got)\b", "", value)
    value = re.sub(r"(?i)\b(?:₹|rs\.?|inr)?\s*" + NUMBER + r"\s*(?:₹|rs\.?|inr|rupees?)?\b", "", value)
    value = re.sub(r"(?i)\b(?:today|yesterday|day before yesterday)\b", "", value)
    value = re.sub(r"(?i)\b(?:on|for|from)\b", "", value)
    value = re.sub(r"\s+", " ", value).strip(" ,.;!?")
    return value[:1].upper() + value[1:] if value else ""


def _transaction_date(text):
    lowered = text.lower()
    for phrase, days in DATE_WORDS.items():
        if phrase in lowered:
            return (date.today() + timedelta(days=days)).isoformat()
    return date.today().isoformat()


def _split_sentences(text):
    """Split only conjunctions that introduce a second spoken amount."""
    parts = re.split(r"\s+\band\b\s+", text, flags=re.IGNORECASE)
    if len(parts) <= 1:
        return [text]
    segments = [parts[0]]
    for part in parts[1:]:
        if AMOUNT_RE.search(part):
            segments.append(part)
        else:
            segments[-1] += " and " + part
    return segments


def parse_transaction_text(text):
    """Parse one or more spoken entries; missing amounts return a friendly error."""
    if not isinstance(text, str) or not text.strip():
        return {
            "success": False,
            "message": "Tell me an amount and what it was for, like “Spent 180 on lunch.”",
            "transactions": [],
            "parser_source": "local_fallback",
        }

    parsed = []
    for segment in _split_sentences(text.strip()):
        match = AMOUNT_RE.search(segment)
        if not match:
            return {
                "success": False,
                "message": "I couldn't hear an amount. Please say the amount, for example “Paid 750 for electricity.”",
                "transactions": [],
                "parser_source": "local_fallback",
            }
        try:
            amount = _amount_value(match.group(1))
        except (ValueError, OverflowError):
            return {
                "success": False,
                "message": "I couldn't understand that amount. Please try saying it again.",
                "transactions": [],
                "parser_source": "local_fallback",
            }
        if amount <= 0 or amount > 1_000_000_000_000:
            return {
                "success": False,
                "message": "Please use an amount greater than zero and smaller than one trillion.",
                "transactions": [],
                "parser_source": "local_fallback",
            }
        transaction_type = _classify(segment)
        category, description = _category_and_description(segment, transaction_type)
        parsed.append(
            {
                "amount": amount,
                "transaction_type": transaction_type,
                "category": category,
                "description": description,
                "transaction_date": _transaction_date(segment),
            }
        )
    return {
        "success": True,
        "message": f"Ready to add {len(parsed)} transaction{'s' if len(parsed) != 1 else ''}.",
        "transactions": parsed,
        "parser_source": "local_fallback",
    }
