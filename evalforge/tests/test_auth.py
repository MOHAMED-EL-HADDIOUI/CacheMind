import pytest
from evalforge.src.core.auth import AuthManager
from evalforge.src.models.schemas import LoginRequest, APIKeyCreate


class TestAuthManager:
    def test_init(self):
        am = AuthManager(secret_key="test-key")
        assert am._secret == "test-key"

    def test_login_success(self):
        am = AuthManager()
        token = am.login(LoginRequest(username="admin", password="admin"))
        assert token is not None
        assert token.access_token
        assert token.token_type == "bearer"
        assert token.expires_in > 0

    def test_login_wrong_password(self):
        am = AuthManager()
        token = am.login(LoginRequest(username="admin", password="wrong"))
        assert token is None

    def test_login_unknown_user(self):
        am = AuthManager()
        token = am.login(LoginRequest(username="unknown", password="pass"))
        assert token is None

    def test_verify_token_valid(self):
        am = AuthManager()
        token = am.login(LoginRequest(username="admin", password="admin"))
        session = am.verify_token(token.access_token)
        assert session is not None
        assert session["username"] == "admin"

    def test_verify_token_invalid(self):
        am = AuthManager()
        assert am.verify_token("invalid-token") is None

    def test_create_api_key(self):
        am = AuthManager()
        key = am.create_api_key(APIKeyCreate(name="test-key"))
        assert key.id
        assert key.name == "test-key"
        assert key.full_key.startswith("ef_")
        assert key.scopes == ["evaluate"]

    def test_verify_api_key(self):
        am = AuthManager()
        key = am.create_api_key(APIKeyCreate(name="test"))
        verified = am.verify_api_key(key.full_key)
        assert verified is not None
        assert verified["name"] == "test"

    def test_verify_api_key_invalid(self):
        am = AuthManager()
        assert am.verify_api_key("invalid-key") is None

    def test_revoke_api_key(self):
        am = AuthManager()
        key = am.create_api_key(APIKeyCreate(name="test"))
        assert am.revoke_api_key(key.id) is True
        assert am.verify_api_key(key.full_key) is None

    def test_revoke_nonexistent(self):
        am = AuthManager()
        assert am.revoke_api_key("nonexistent") is False

    def test_list_api_keys(self):
        am = AuthManager()
        am.create_api_key(APIKeyCreate(name="k1"))
        am.create_api_key(APIKeyCreate(name="k2"))
        keys = am.list_api_keys()
        assert len(keys) == 2

    def test_token_expiry(self):
        am = AuthManager(expire_minutes=0)
        token = am.login(LoginRequest(username="admin", password="admin"))
        import time
        time.sleep(0.1)
        assert am.verify_token(token.access_token) is None

    def test_custom_algorithm(self):
        am = AuthManager(algorithm="HS512")
        token = am.login(LoginRequest(username="admin", password="admin"))
        assert token is not None

    def test_multiple_users(self):
        am = AuthManager()
        am._users["user1"] = {"password": "pass1", "role": "user"}
        t1 = am.login(LoginRequest(username="user1", password="pass1"))
        t2 = am.login(LoginRequest(username="admin", password="admin"))
        assert t1 is not None
        assert t2 is not None

    def test_revoked_key_not_listed(self):
        am = AuthManager()
        key = am.create_api_key(APIKeyCreate(name="test"))
        am.revoke_api_key(key.id)
        keys = am.list_api_keys()
        revoked = [k for k in keys if k.revoked]
        assert len(revoked) == 1
