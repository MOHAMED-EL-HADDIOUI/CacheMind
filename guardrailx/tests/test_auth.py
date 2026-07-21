from src.core.auth import auth_manager


class TestAuth:
    def test_create_and_verify_token(self):
        result = auth_manager.create_token("testuser")
        assert "access_token" in result
        payload = auth_manager.verify_token(result["access_token"])
        assert payload["sub"] == "testuser"

    def test_invalid_token(self):
        assert auth_manager.verify_token("bad.token.here") is None

    def test_revoke_token(self):
        result = auth_manager.create_token("testuser")
        auth_manager.revoke_token(result["access_token"])
        assert auth_manager.verify_token(result["access_token"]) is None

    def test_authenticate_user(self):
        assert auth_manager.authenticate_user("admin", "admin") is True
        assert auth_manager.authenticate_user("admin", "wrong") is False

    def test_api_key_lifecycle(self):
        result = auth_manager.create_api_key("test-key")
        assert result["full_key"].startswith("grx_")
        info = auth_manager.verify_api_key(result["full_key"])
        assert info is not None
        auth_manager.revoke_api_key(result["id"])
        assert auth_manager.verify_api_key(result["full_key"]) is None
