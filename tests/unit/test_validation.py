import uuid
from unittest.mock import Mock

import pytest

from src.models.errors import BadRequestError
from src.utils.validation import validate_uuid, get_client_ip


class TestValidateUuid:
    def test_valid_uuid_returns_true(self):
        assert validate_uuid(str(uuid.uuid4())) is True

    def test_invalid_uuid_raises_bad_request_error(self):
        with pytest.raises(BadRequestError) as exc_info:
            validate_uuid("not-a-uuid")
        assert "Invalid UUID format" in exc_info.value.message


class TestGetClientIp:
    def test_uses_x_forwarded_for_single_ip(self):
        request = Mock()
        request.headers = {"X-Forwarded-For": "203.0.113.5"}
        assert get_client_ip(request) == "203.0.113.5"

    def test_uses_first_ip_from_x_forwarded_for_chain(self):
        request = Mock()
        request.headers = {"X-Forwarded-For": "203.0.113.5, 10.0.0.1, 10.0.0.2"}
        assert get_client_ip(request) == "203.0.113.5"

    def test_strips_whitespace_from_forwarded_ip(self):
        request = Mock()
        request.headers = {"X-Forwarded-For": "  203.0.113.5  , 10.0.0.1"}
        assert get_client_ip(request) == "203.0.113.5"

    def test_falls_back_to_remote_addr_without_header(self):
        request = Mock()
        request.headers = {}
        request.remote_addr = "127.0.0.1"
        assert get_client_ip(request) == "127.0.0.1"

    def test_falls_back_to_unknown_without_remote_addr(self):
        request = Mock()
        request.headers = {}
        request.remote_addr = None
        assert get_client_ip(request) == "unknown"
