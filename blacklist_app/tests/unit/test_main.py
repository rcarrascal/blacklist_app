from src import main


class TestAppFactory:
    def test_app_is_created(self):
        assert main.app is not None
        assert main.app.name == "src.main"

    def test_blueprint_is_registered(self):
        assert "blacklist" in main.app.blueprints


class TestErrorHandlers:
    def test_not_found_handler_returns_404(self):
        with main.app.app_context():
            response, status = main.not_found(None)
            assert status == 404
            assert response.get_json()["error"] == "Not Found"

    def test_internal_error_handler_returns_500(self):
        with main.app.app_context():
            response, status = main.internal_error(None)
            assert status == 500
            assert response.get_json()["error"] == "Internal Server Error"

    def test_client_gets_404_for_unknown_route(self):
        client = main.app.test_client()
        response = client.get("/this-route-does-not-exist")
        assert response.status_code == 404
        assert response.get_json()["error"] == "Not Found"
