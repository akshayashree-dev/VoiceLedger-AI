from datetime import date

import pytest
from pydantic import ValidationError

from backend.schemas import validate_transaction


def test_valid_transaction_normalizes_date():
    result = validate_transaction({
        "amount": "180",
        "transaction_type": "expense",
        "category": "Food",
        "description": "Lunch",
    })
    assert result.amount == 180
    assert result.transaction_date == date.today()


@pytest.mark.parametrize(
    "payload",
    [
        {"amount": 0, "transaction_type": "expense", "category": "Food", "description": "Lunch"},
        {"amount": -1, "transaction_type": "expense", "category": "Food", "description": "Lunch"},
        {"amount": 10, "transaction_type": "transfer", "category": "Food", "description": "Lunch"},
        {"amount": 10, "transaction_type": "income", "category": " ", "description": "Pay"},
    ],
)
def test_rejects_invalid_transaction(payload):
    with pytest.raises(ValidationError):
        validate_transaction(payload)
