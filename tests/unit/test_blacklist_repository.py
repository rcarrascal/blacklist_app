from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from src.models.errors import ConflictError
from src.repositories.blacklist_repository import BlacklistRepository


@pytest.fixture
def repository():
    return BlacklistRepository()


@pytest.fixture
def blacklist_data():
    return {
        "id": "some-id",
        "email": "user@example.com",
        "app_uuid": "app-uuid",
        "blocked_reason": "Spam",
        "ip_address": "127.0.0.1",
    }


class TestCreate:
    @patch("src.repositories.blacklist_repository.db")
    @patch("src.repositories.blacklist_repository.Blacklist")
    def test_create_success(self, mock_blacklist_cls, mock_db, repository, blacklist_data):
        mock_instance = MagicMock()
        mock_blacklist_cls.return_value = mock_instance

        result = repository.create(blacklist_data)

        mock_blacklist_cls.assert_called_once_with(**blacklist_data)
        mock_db.session.add.assert_called_once_with(mock_instance)
        mock_db.session.commit.assert_called_once()
        mock_db.session.refresh.assert_called_once_with(mock_instance)
        assert result is mock_instance

    @patch("src.repositories.blacklist_repository.db")
    @patch("src.repositories.blacklist_repository.Blacklist")
    def test_create_raises_conflict_on_unique_constraint(
        self, mock_blacklist_cls, mock_db, repository, blacklist_data
    ):
        mock_db.session.commit.side_effect = IntegrityError(
            "statement", "params", Exception("UNIQUE constraint failed")
        )

        with pytest.raises(ConflictError) as exc_info:
            repository.create(blacklist_data)

        assert blacklist_data["email"] in str(exc_info.value)
        mock_db.session.rollback.assert_called_once()

    @patch("src.repositories.blacklist_repository.db")
    @patch("src.repositories.blacklist_repository.Blacklist")
    def test_create_raises_conflict_on_duplicate_key(
        self, mock_blacklist_cls, mock_db, repository, blacklist_data
    ):
        mock_db.session.commit.side_effect = IntegrityError(
            "statement", "params", Exception("duplicate key value violates")
        )

        with pytest.raises(ConflictError):
            repository.create(blacklist_data)

        mock_db.session.rollback.assert_called_once()

    @patch("src.repositories.blacklist_repository.db")
    @patch("src.repositories.blacklist_repository.Blacklist")
    def test_create_reraises_other_integrity_errors(
        self, mock_blacklist_cls, mock_db, repository, blacklist_data
    ):
        mock_db.session.commit.side_effect = IntegrityError(
            "statement", "params", Exception("not null constraint failed")
        )

        with pytest.raises(IntegrityError):
            repository.create(blacklist_data)

        mock_db.session.rollback.assert_called_once()


class TestGetByEmail:
    @patch("src.repositories.blacklist_repository.db")
    def test_returns_entry_when_found(self, mock_db, repository):
        expected = MagicMock()
        mock_db.session.query.return_value.filter.return_value.first.return_value = expected

        result = repository.get_by_email("user@example.com")

        assert result is expected

    @patch("src.repositories.blacklist_repository.db")
    def test_returns_none_when_not_found(self, mock_db, repository):
        mock_db.session.query.return_value.filter.return_value.first.return_value = None

        result = repository.get_by_email("missing@example.com")

        assert result is None


class TestExistsByEmail:
    @patch("src.repositories.blacklist_repository.db")
    def test_returns_true_when_exists(self, mock_db, repository):
        mock_db.session.query.return_value.filter.return_value.first.return_value = MagicMock()

        assert repository.exists_by_email("user@example.com") is True

    @patch("src.repositories.blacklist_repository.db")
    def test_returns_false_when_not_exists(self, mock_db, repository):
        mock_db.session.query.return_value.filter.return_value.first.return_value = None

        assert repository.exists_by_email("missing@example.com") is False
