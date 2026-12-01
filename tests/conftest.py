import pytest


@pytest.fixture
def app(tmp_path, monkeypatch):
    database_path = tmp_path / "test-voiceledger.db"
    monkeypatch.setenv("DATABASE_PATH", str(database_path))
    from backend.database import init_db
    from backend.app import app as flask_app

    init_db()
    flask_app.config.update(TESTING=True)
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()
