from unittest.mock import patch

import pytest
from flask import Flask
from marshmallow import ValidationError

from src.models.errors import ConflictError
from src.routes.blacklist_router import blacklist_bp

AUTH_HEADERS = {"Authorization": "Bearer test-bearer-token"}


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(blacklist_bp)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


class TestCreateBlacklist:
    def test_missing_auth_header_returns_401(self, client):
        response = client.post("/blacklists", json={"email": "user@example.com"})
        assert response.status_code == 401

    def test_missing_body_returns_400(self, client):
        response = client.post(
            "/blacklists", data="null", content_type="application/json", headers=AUTH_HEADERS
        )
        assert response.status_code == 400
        assert response.get_json()["message"] == "Request body is required"

    def test_malformed_json_body_returns_500(self, client):
        response = client.post(
            "/blacklists", data="", content_type="application/json", headers=AUTH_HEADERS
        )
        assert response.status_code == 500
        assert response.get_json()["error"] == "Internal Server Error"

    def test_validation_error_returns_400(self, client):
        response = client.post(
            "/blacklists", json={"app_uuid": "not-a-uuid"}, headers=AUTH_HEADERS
        )
        assert response.status_code == 400
        body = response.get_json()
        assert body["message"] == "Validation failed"
        assert "email" in body["details"]

    @patch("src.routes.blacklist_router.blacklist_service")
    def test_success_returns_201(self, mock_service, client):
        mock_service.add_to_blacklist.return_value = {
            "message": "Email user@example.com added to blacklist successfully",
            "id": "some-id",
            "email": "user@example.com",
            "created_at": "2026-01-01T00:00:00+00:00",
        }

        response = client.post(
            "/blacklists",
            json={
                "email": "user@example.com",
                "app_uuid": "123e4567-e89b-12d3-a456-426614174000",
                "blocked_reason": "Spam",
            },
            headers=AUTH_HEADERS,
        )

        assert response.status_code == 201
        assert response.get_json()["id"] == "some-id"
        mock_service.add_to_blacklist.assert_called_once()

    @patch("src.routes.blacklist_router.blacklist_service")
    def test_conflict_error_returns_409(self, mock_service, client):
        mock_service.add_to_blacklist.side_effect = ConflictError(
            "Email user@example.com is already in the blacklist"
        )

        response = client.post(
            "/blacklists",
            json={
                "email": "user@example.com",
                "app_uuid": "123e4567-e89b-12d3-a456-426614174000",
            },
            headers=AUTH_HEADERS,
        )

        assert response.status_code == 409
        assert response.get_json()["error"] == "Conflict"

    @patch("src.routes.blacklist_router.blacklist_service")
    def test_unexpected_error_returns_500(self, mock_service, client):
        mock_service.add_to_blacklist.side_effect = RuntimeError("boom")

        response = client.post(
            "/blacklists",
            json={
                "email": "user@example.com",
                "app_uuid": "123e4567-e89b-12d3-a456-426614174000",
            },
            headers=AUTH_HEADERS,
        )

        assert response.status_code == 500
        assert response.get_json()["error"] == "Internal Server Error"


class TestCheckBlacklist:
    def test_missing_auth_header_returns_401(self, client):
        response = client.get("/blacklists/user@example.com")
        assert response.status_code == 401

    @patch("src.routes.blacklist_router.blacklist_service")
    def test_success_returns_200(self, mock_service, client):
        mock_service.check_blacklist.return_value = {
            "is_blacklisted": True,
            "email": "user@example.com",
            "blocked_reason": "Spam",
        }

        response = client.get("/blacklists/user@example.com", headers=AUTH_HEADERS)

        assert response.status_code == 200
        assert response.get_json()["is_blacklisted"] is True

    @patch("src.routes.blacklist_router.blacklist_service")
    def test_unexpected_error_returns_500(self, mock_service, client):
        mock_service.check_blacklist.side_effect = RuntimeError("boom")

        response = client.get("/blacklists/user@example.com", headers=AUTH_HEADERS)

        assert response.status_code == 500
        assert response.get_json()["error"] == "Internal Server Error"


class TestPing:
    def test_ping_returns_200_without_auth(self, client):
        response = client.get("/blacklists/ping")
        assert response.status_code == 200
        assert response.get_json()["message"] == "pong"
