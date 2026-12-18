from pydantic import SecretStr

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_verifies_only_the_original_password():
    password_hash = hash_password("a-very-secure-password")

    assert password_hash.startswith("$argon2id$")
    assert verify_password("a-very-secure-password", password_hash)
    assert not verify_password("a-different-password", password_hash)


def test_access_token_has_the_expected_user_and_claims():
    settings = Settings(
        _env_file=None,
        jwt_secret=SecretStr("test-secret-that-is-long-enough-to-sign-tokens"),
    )

    token = create_access_token("507f1f77bcf86cd799439011", settings)
    payload = decode_access_token(token, settings)

    assert payload["sub"] == "507f1f77bcf86cd799439011"
    assert payload["type"] == "access"
    assert payload["iss"] == settings.jwt_issuer
