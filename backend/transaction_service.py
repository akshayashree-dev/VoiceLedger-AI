"""Parameterized persistence operations for ledger transactions."""

from backend.database import database_connection
from backend.schemas import transaction_to_dict


def create_transaction(model):
    with database_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO transactions
               (amount, transaction_type, category, description, transaction_date)
               VALUES (?, ?, ?, ?, ?)""",
            model.database_values(),
        )
        row = connection.execute(
            "SELECT * FROM transactions WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return transaction_to_dict(row)


def list_transactions(limit=200, offset=0, transaction_type=None):
    query = "SELECT * FROM transactions"
    parameters = []
    if transaction_type:
        query += " WHERE transaction_type = ?"
        parameters.append(transaction_type)
    query += " ORDER BY transaction_date DESC, id DESC LIMIT ? OFFSET ?"
    parameters.extend((limit, offset))
    with database_connection() as connection:
        rows = connection.execute(query, parameters).fetchall()
        return [transaction_to_dict(row) for row in rows]


def get_transaction(tx_id):
    with database_connection() as connection:
        row = connection.execute(
            "SELECT * FROM transactions WHERE id = ?", (tx_id,)
        ).fetchone()
        return transaction_to_dict(row) if row else None


def update_transaction(tx_id, model):
    with database_connection() as connection:
        cursor = connection.execute(
            """UPDATE transactions SET amount = ?, transaction_type = ?, category = ?,
               description = ?, transaction_date = ? WHERE id = ?""",
            model.database_values() + (tx_id,),
        )
        if cursor.rowcount == 0:
            return None
        row = connection.execute(
            "SELECT * FROM transactions WHERE id = ?", (tx_id,)
        ).fetchone()
        return transaction_to_dict(row)


def delete_transaction(tx_id):
    with database_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM transactions WHERE id = ?", (tx_id,)
        )
        return cursor.rowcount > 0
