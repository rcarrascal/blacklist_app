import pytest
from flask import Flask

from src.db.database import db, init_db, create_tables


class TestInitDb:
    def test_raises_when_database_url_missing(self, monkeypatch):
        monkeypatch.delenv("DATABASE_URL", raising=False)
        app = Flask(__name__)

        with pytest.raises(ValueError, match="DATABASE_URL"):
            init_db(app)

    def test_configures_app_and_returns_db(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
        app = Flask(__name__)

        result = init_db(app)

        assert result is db
        assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"
        assert app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] is False


class TestCreateTables:
    def test_creates_tables_without_error(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
        app = Flask(__name__)
        init_db(app)

        create_tables(app)
