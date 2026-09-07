from src.db.models import Blacklist


class TestBlacklistModel:
    def test_repr_includes_email(self):
        entry = Blacklist(
            id="some-id",
            email="user@example.com",
            app_uuid="app-uuid",
            ip_address="127.0.0.1",
        )

        assert repr(entry) == "<Blacklist user@example.com>"

    def test_tablename(self):
        assert Blacklist.__tablename__ == "blacklists"
