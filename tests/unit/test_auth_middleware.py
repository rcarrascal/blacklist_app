import pytest
from flask import Flask

from src.middleware.auth_middleware import require_bearer_token


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["TESTING"] = True

    @app.route("/protected")
    @require_bearer_token
    def protected():
        return {"message": "ok"}, 200

    return app


@pytest.fixture
def client(app):
    return app.test_client()


class TestRequireBearerToken:
    def test_missing_authorization_header_returns_401(self, client):
        response = client.get("/protected")
        assert response.status_code == 401
        assert response.get_json()["message"] == "Authorization header is missing"

    def test_malformed_header_wrong_scheme_returns_401(self, client):
        response = client.get("/protected", headers={"Authorization": "Basic sometoken"})
        assert response.status_code == 401
        assert "Invalid authorization header format" in response.get_json()["message"]

    def test_malformed_header_missing_token_returns_401(self, client):
        response = client.get("/protected", headers={"Authorization": "Bearer"})
        assert response.status_code == 401
        assert "Invalid authorization header format" in response.get_json()["message"]

    def test_malformed_header_extra_parts_returns_401(self, client):
        response = client.get("/protected", headers={"Authorization": "Bearer token extra"})
        assert response.status_code == 401

    def test_missing_bearer_token_env_returns_500(self, client, monkeypatch):
        monkeypatch.delenv("BEARER_TOKEN", raising=False)
        response = client.get("/protected", headers={"Authorization": "Bearer anytoken"})
        assert response.status_code == 500
        assert "BEARER_TOKEN environment variable is not configured" in response.get_json()["message"]

    def test_invalid_token_returns_401(self, client, monkeypatch):
        monkeypatch.setenv("BEARER_TOKEN", "expected-token")
        response = client.get("/protected", headers={"Authorization": "Bearer wrong-token"})
        assert response.status_code == 401
        assert response.get_json()["message"] == "Invalid bearer token"

    def test_valid_token_calls_wrapped_function(self, client, monkeypatch):
        monkeypatch.setenv("BEARER_TOKEN", "expected-token")
        response = client.get("/protected", headers={"Authorization": "Bearer expected-token"})
        assert response.status_code == 200
        assert response.get_json()["message"] == "ok"
