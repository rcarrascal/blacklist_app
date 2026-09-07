from src.models.errors import (
    BadRequestError,
    NotFoundError,
    UnauthorizedError,
    ConflictError,
)


class TestBadRequestError:
    def test_default_message(self):
        error = BadRequestError()
        assert error.message == "Bad request"
        assert error.errors is None
        assert str(error) == "Bad request"

    def test_custom_message_and_errors(self):
        details = {"email": ["Invalid email format"]}
        error = BadRequestError("Invalid payload", errors=details)
        assert error.message == "Invalid payload"
        assert error.errors == details
        assert str(error) == "Invalid payload"

    def test_is_exception(self):
        assert isinstance(BadRequestError(), Exception)


class TestNotFoundError:
    def test_default_message(self):
        error = NotFoundError()
        assert error.message == "Resource not found"
        assert str(error) == "Resource not found"

    def test_custom_message(self):
        error = NotFoundError("Blacklist entry not found")
        assert error.message == "Blacklist entry not found"

    def test_is_exception(self):
        assert isinstance(NotFoundError(), Exception)


class TestUnauthorizedError:
    def test_default_message(self):
        error = UnauthorizedError()
        assert error.message == "Unauthorized"
        assert str(error) == "Unauthorized"

    def test_custom_message(self):
        error = UnauthorizedError("Invalid bearer token")
        assert error.message == "Invalid bearer token"

    def test_is_exception(self):
        assert isinstance(UnauthorizedError(), Exception)


class TestConflictError:
    def test_default_message(self):
        error = ConflictError()
        assert error.message == "Resource already exists"
        assert str(error) == "Resource already exists"

    def test_custom_message(self):
        error = ConflictError("Email already blacklisted")
        assert error.message == "Email already blacklisted"

    def test_is_exception(self):
        assert isinstance(ConflictError(), Exception)
