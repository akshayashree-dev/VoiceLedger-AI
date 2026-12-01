def test_empty_analytics_are_zero_and_empty(client):
    assert client.get("/api/analytics/summary").json == {
        "total_income": 0,
        "total_expenses": 0,
        "balance": 0,
        "transaction_count": 0,
    }
    assert client.get("/api/analytics/categories").json["categories"] == []
    trends = client.get("/api/analytics/trends").json["trends"]
    assert len(trends) == 6
    assert all(item["income"] == item["expenses"] == 0 for item in trends)


def test_summary_and_categories_update(client):
    client.post("/api/transactions", json={
        "amount": 5000, "transaction_type": "income", "category": "Freelance",
        "description": "Project work", "transaction_date": "2026-11-04",
    })
    client.post("/api/transactions", json={
        "amount": 750, "transaction_type": "expense", "category": "Utilities",
        "description": "Electricity", "transaction_date": "2026-11-05",
    })
    summary = client.get("/api/analytics/summary").json
    assert summary["balance"] == 4250
    assert summary["total_income"] == 5000
    assert summary["total_expenses"] == 750
    assert {item["category"] for item in client.get("/api/analytics/categories").json["categories"]} == {"Freelance", "Utilities"}
