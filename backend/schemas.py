"""Validated request models and small serialization helpers."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: float = Field(gt=0, allow_inf_nan=False)
    transaction_type: Literal["income", "expense"]
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=240)
    transaction_date: date = Field(default_factory=date.today)

    @field_validator("category", "description")
    @classmethod
    def reject_blank_text(cls, value):
        if not value.strip():
            raise ValueError("This field cannot be blank.")
        return value

    def database_values(self):
        return (
            float(self.amount),
            self.transaction_type,
            self.category,
            self.description,
            self.transaction_date.isoformat(),
        )


def validate_transaction(payload):
    """Validate a mapping and return a normalized transaction model."""
    return TransactionInput.model_validate(payload)


def transaction_to_dict(row):
    """Convert a SQLite row to the public API representation."""
    return {
        "id": row["id"],
        "amount": float(row["amount"]),
        "transaction_type": row["transaction_type"],
        "category": row["category"],
        "description": row["description"],
        "transaction_date": row["transaction_date"],
        "created_at": row["created_at"],
    }
