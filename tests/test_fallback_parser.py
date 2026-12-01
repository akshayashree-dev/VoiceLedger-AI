from backend.fallback_parser import parse_transaction_text


def test_common_expense_and_income_phrases():
    lunch = parse_transaction_text("I spent 180 rupees on lunch")["transactions"][0]
    assert (lunch["amount"], lunch["transaction_type"], lunch["category"], lunch["description"]) == (180, "expense", "Food", "Lunch")
    freelance = parse_transaction_text("Received 5000 rupees from freelance work")["transactions"][0]
    assert (freelance["amount"], freelance["transaction_type"], freelance["category"]) == (5000, "income", "Freelance")
    utilities = parse_transaction_text("Paid 750 for electricity")["transactions"][0]
    assert (utilities["amount"], utilities["category"], utilities["description"]) == (750, "Utilities", "Electricity")


def test_currency_k_compound_and_relative_date():
    parsed = parse_transaction_text("I spent ₹5k on lunch and 50 on auto")
    assert [item["amount"] for item in parsed["transactions"]] == [5000, 50]
    assert parsed["transactions"][1]["category"] == "Transport"
    yesterday = parse_transaction_text("Bought groceries for 1200 yesterday")["transactions"][0]
    assert yesterday["amount"] == 1200
    assert yesterday["transaction_date"] != parse_transaction_text("Bought groceries for 1200 today")["transactions"][0]["transaction_date"]


def test_plain_and_prefixed_currency_and_missing_amount():
    assert parse_transaction_text("Spent INR 2k on books")["transactions"][0]["amount"] == 2000
    assert parse_transaction_text("Paid 10 rupees for tea")["transactions"][0]["amount"] == 10
    missing = parse_transaction_text("I spent money on lunch")
    assert not missing["success"]
    assert missing["transactions"] == []
    assert missing["parser_source"] == "local_fallback"


def test_messy_input_never_raises():
    for text in (None, "", "   ", "???", "and and spent yesterday"):
        assert parse_transaction_text(text)["success"] is False
