from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from src.services.blacklist_service import BlacklistService


@pytest.fixture
def service():
    with patch("src.services.blacklist_service.BlacklistRepository") as mock_repo_cls:
        instance = BlacklistService()
        instance.repository = mock_repo_cls.return_value
        yield instance


class TestAddToBlacklist:
    def test_creates_entry_and_returns_confirmation(self, service):
        created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        mock_blacklist = MagicMock()
        mock_blacklist.id = "generated-id"
        mock_blacklist.email = "user@example.com"
        mock_blacklist.created_at = created_at
        service.repository.create.return_value = mock_blacklist

        result = service.add_to_blacklist(
            email="user@example.com",
            app_uuid="app-uuid",
            blocked_reason="Spam",
            ip_address="127.0.0.1",
        )

        call_args = service.repository.create.call_args[0][0]
        assert call_args["email"] == "user@example.com"
        assert call_args["app_uuid"] == "app-uuid"
        assert call_args["blocked_reason"] == "Spam"
        assert call_args["ip_address"] == "127.0.0.1"
        assert "id" in call_args

        assert result["id"] == "generated-id"
        assert result["email"] == "user@example.com"
        assert result["created_at"] == created_at.isoformat()
        assert "added to blacklist successfully" in result["message"]

    def test_generates_unique_id_per_call(self, service):
        service.repository.create.return_value = MagicMock(
            id="x", email="user@example.com", created_at=datetime.now(timezone.utc)
        )
        service.add_to_blacklist("user@example.com", "app-uuid", None, "127.0.0.1")
        first_id = service.repository.create.call_args[0][0]["id"]

        service.add_to_blacklist("user2@example.com", "app-uuid", None, "127.0.0.1")
        second_id = service.repository.create.call_args[0][0]["id"]

        assert first_id != second_id


class TestCheckBlacklist:
    def test_returns_blacklisted_true_when_found(self, service):
        entry = MagicMock(blocked_reason="Spam activity")
        service.repository.get_by_email.return_value = entry

        result = service.check_blacklist("user@example.com")

        assert result == {
            "is_blacklisted": True,
            "email": "user@example.com",
            "blocked_reason": "Spam activity",
        }

    def test_returns_blacklisted_false_when_not_found(self, service):
        service.repository.get_by_email.return_value = None

        result = service.check_blacklist("user@example.com")

        assert result == {
            "is_blacklisted": False,
            "email": "user@example.com",
            "blocked_reason": None,
        }
