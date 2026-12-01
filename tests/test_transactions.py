def test_crud_api_and_missing_record(client):
    payload = {
        "amount": 180,
        "transaction_type": "expense",
        "category": "Food",
        "description": "Lunch",
        "transaction_date": "2026-01-02",
    }
    created = client.post("/api/transactions", json=payload)
    assert created.status_code == 201
    transaction_id = created.json["transaction"]["id"]
    assert client.get(f"/api/transactions/{transaction_id}").json["transaction"]["amount"] == 180

    updated = dict(payload, amount=200, description="Dinner")
    assert client.put(f"/api/transactions/{transaction_id}", json=updated).json["transaction"]["amount"] == 200
    assert client.get("/api/transactions").json["transactions"][0]["description"] == "Dinner"
    assert client.delete(f"/api/transactions/{transaction_id}").json["deleted"] is True
    assert client.get(f"/api/transactions/{transaction_id}").status_code == 404


def test_invalid_input_and_global_json_errors(client):
    assert client.post("/api/transactions", json={"amount": -3}).status_code == 400
    unknown = client.get("/api/unknown")
    assert unknown.status_code == 404
    assert set(unknown.json) == {"error", "hint"}
    assert client.get("/api/health").json["engine"] == "local_fallback"


def test_parse_auto_saves_compound_entries(client):
    response = client.post(
        "/api/parse",
        json={"text": "I spent 180 on lunch and 50 on auto", "auto_save": True},
    )
    assert response.status_code == 200
    assert len(response.json["saved"]) == 2
    assert len(client.get("/api/transactions").json["transactions"]) == 2
