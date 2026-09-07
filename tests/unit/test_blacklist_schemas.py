import uuid
from datetime import datetime, timezone

import pytest
from marshmallow import ValidationError

from src.models.blacklist import (
    BlacklistCreateSchema,
    BlacklistResponseSchema,
    BlacklistCheckResponseSchema,
    validate_uuid_format,
)


class TestValidateUuidFormat:
    def test_valid_uuid_passes(self):
        validate_uuid_format(str(uuid.uuid4()))

    def test_invalid_string_raises(self):
        with pytest.raises(ValidationError):
            validate_uuid_format("not-a-uuid")

    def test_none_raises(self):
        with pytest.raises(ValidationError):
            validate_uuid_format(None)

    def test_non_string_raises(self):
        with pytest.raises(ValidationError):
            validate_uuid_format(12345)


class TestBlacklistCreateSchema:
    def setup_method(self):
        self.schema = BlacklistCreateSchema()

    def test_valid_payload_loads_successfully(self):
        payload = {
            "email": "user@example.com",
            "app_uuid": str(uuid.uuid4()),
            "blocked_reason": "Spam activity detected",
        }
        result = self.schema.load(payload)
        assert result["email"] == payload["email"]
        assert result["app_uuid"] == payload["app_uuid"]
        assert result["blocked_reason"] == payload["blocked_reason"]

    def test_blocked_reason_is_optional(self):
        payload = {"email": "user@example.com", "app_uuid": str(uuid.uuid4())}
        result = self.schema.load(payload)
        assert "blocked_reason" not in result

    def test_blocked_reason_allows_none(self):
        payload = {
            "email": "user@example.com",
            "app_uuid": str(uuid.uuid4()),
            "blocked_reason": None,
        }
        result = self.schema.load(payload)
        assert result["blocked_reason"] is None

    def test_missing_email_raises_validation_error(self):
        payload = {"app_uuid": str(uuid.uuid4())}
        with pytest.raises(ValidationError) as exc_info:
            self.schema.load(payload)
        assert "email" in exc_info.value.messages

    def test_invalid_email_format_raises_validation_error(self):
        payload = {"email": "not-an-email", "app_uuid": str(uuid.uuid4())}
        with pytest.raises(ValidationError) as exc_info:
            self.schema.load(payload)
        assert "email" in exc_info.value.messages

    def test_missing_app_uuid_raises_validation_error(self):
        payload = {"email": "user@example.com"}
        with pytest.raises(ValidationError) as exc_info:
            self.schema.load(payload)
        assert "app_uuid" in exc_info.value.messages

    def test_invalid_app_uuid_raises_validation_error(self):
        payload = {"email": "user@example.com", "app_uuid": "not-a-uuid"}
        with pytest.raises(ValidationError) as exc_info:
            self.schema.load(payload)
        assert "app_uuid" in exc_info.value.messages

    def test_blocked_reason_too_long_raises_validation_error(self):
        payload = {
            "email": "user@example.com",
            "app_uuid": str(uuid.uuid4()),
            "blocked_reason": "x" * 256,
        }
        with pytest.raises(ValidationError) as exc_info:
            self.schema.load(payload)
        assert "blocked_reason" in exc_info.value.messages


class TestBlacklistResponseSchema:
    def test_dump_serializes_all_fields(self):
        schema = BlacklistResponseSchema()
        data = {
            "id": str(uuid.uuid4()),
            "email": "user@example.com",
            "app_uuid": str(uuid.uuid4()),
            "blocked_reason": "Spam",
            "ip_address": "127.0.0.1",
            "created_at": datetime.now(timezone.utc),
        }
        result = schema.dump(data)
        assert result["id"] == data["id"]
        assert result["email"] == data["email"]
        assert result["ip_address"] == data["ip_address"]


class TestBlacklistCheckResponseSchema:
    def test_dump_blacklisted_entry(self):
        schema = BlacklistCheckResponseSchema()
        data = {"is_blacklisted": True, "email": "user@example.com", "blocked_reason": "Spam"}
        result = schema.dump(data)
        assert result == data

    def test_dump_non_blacklisted_entry(self):
        schema = BlacklistCheckResponseSchema()
        data = {"is_blacklisted": False, "email": "user@example.com", "blocked_reason": None}
        result = schema.dump(data)
        assert result["is_blacklisted"] is False
        assert result["blocked_reason"] is None
