"""Small aggregation queries powering the dashboard."""

from datetime import date, timedelta

from backend.database import database_connection


def summary():
    with database_connection() as connection:
        row = connection.execute(
            """SELECT
               COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) income,
               COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) expenses,
               COUNT(*) transaction_count
               FROM transactions"""
        ).fetchone()
    income = round(float(row["income"]), 2)
    expenses = round(float(row["expenses"]), 2)
    return {
        "total_income": income,
        "total_expenses": expenses,
        "balance": round(income - expenses, 2),
        "transaction_count": row["transaction_count"],
    }


def category_breakdown():
    with database_connection() as connection:
        rows = connection.execute(
            """SELECT category, transaction_type, ROUND(SUM(amount), 2) total,
                      COUNT(*) count
               FROM transactions GROUP BY category, transaction_type
               ORDER BY total DESC"""
        ).fetchall()
    return [
        {
            "category": row["category"],
            "transaction_type": row["transaction_type"],
            "total": float(row["total"]),
            "count": row["count"],
        }
        for row in rows
    ]


def monthly_trends(months=6):
    """Return continuous month buckets, including zero-value months."""
    today = date.today()
    first_month = date(today.year, today.month, 1)
    starts = []
    for offset in range(months - 1, -1, -1):
        month_index = first_month.month - 1 - offset
        year = first_month.year + month_index // 12
        month = month_index % 12 + 1
        starts.append(date(year, month, 1))
    start_date = starts[0].isoformat()
    with database_connection() as connection:
        rows = connection.execute(
            """SELECT substr(transaction_date, 1, 7) month, transaction_type,
                      SUM(amount) total
               FROM transactions WHERE transaction_date >= ?
               GROUP BY month, transaction_type""",
            (start_date,),
        ).fetchall()
    values = {}
    for row in rows:
        values[(row["month"], row["transaction_type"])] = float(row["total"])
    result = []
    for month_start in starts:
        key = month_start.strftime("%Y-%m")
        result.append(
            {
                "month": key,
                "label": month_start.strftime("%b"),
                "income": round(values.get((key, "income"), 0), 2),
                "expenses": round(values.get((key, "expense"), 0), 2),
            }
        )
    return result
