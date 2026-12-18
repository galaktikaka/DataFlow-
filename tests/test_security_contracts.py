"""Exercise real security adapters without external services."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from dataflow.api.main import app
from dataflow.domain.errors import Unauthenticated, Unavailable
from dataflow.infrastructure.security.credentials import FernetCredentials
from dataflow.infrastructure.security.passwords import ArgonPasswords
from dataflow.infrastructure.security.tokens import JwtTokens
from dataflow.infrastructure.settings import Settings, get_settings


def test_jwt_types_signature_issuer_and_expiry() -> None:
    secret = secrets.token_urlsafe(48)
    settings = Settings(_env_file=None, jwt_secret=secret)
    tokens = JwtTokens(settings)
    user_id, family_id, token_id = uuid4(), uuid4(), uuid4()
    pair = tokens.issue(user_id, family_id, token_id).pair

    assert tokens.access_subject(pair.access_token) == user_id
    claims = tokens.refresh_claims(pair.refresh_token)
    assert (claims.user_id, claims.family_id, claims.token_id) == (user_id, family_id, token_id)
    with pytest.raises(Unauthenticated):
        tokens.access_subject(pair.refresh_token)
    with pytest.raises(Unauthenticated):
        tokens.refresh_claims(pair.access_token)
    with pytest.raises(Unauthenticated):
        tokens.access_subject(pair.access_token + "invalid")

    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iss": settings.jwt_issuer,
        "iat": now - timedelta(minutes=2),
        "exp": now - timedelta(minutes=1),
        "type": "access",
        "jti": str(uuid4()),
    }
    with pytest.raises(Unauthenticated):
        tokens.access_subject(jwt.encode(payload, secret, algorithm="HS256"))
    payload["exp"] = now + timedelta(minutes=1)
    payload["iss"] = "another-issuer"
    with pytest.raises(Unauthenticated):
        tokens.access_subject(jwt.encode(payload, secret, algorithm="HS256"))


def test_credential_encryption_rejects_wrong_keys_and_missing_configuration() -> None:
    settings = Settings(_env_file=None, credential_encryption_key=Fernet.generate_key().decode())
    cipher = FernetCredentials(settings)
    plaintext = secrets.token_urlsafe(24)
    encrypted = cipher.encrypt(plaintext)
    assert plaintext not in encrypted
    assert cipher.decrypt(encrypted) == plaintext

    other = FernetCredentials(
        Settings(_env_file=None, credential_encryption_key=Fernet.generate_key().decode())
    )
    with pytest.raises(Unavailable):
        other.decrypt(encrypted)
    with pytest.raises(Unavailable):
        FernetCredentials(Settings(_env_file=None, credential_encryption_key=None)).encrypt(
            plaintext
        )


async def test_password_hash_and_verification() -> None:
    passwords = ArgonPasswords()
    password = secrets.token_urlsafe(24)
    hashed = await passwords.hash(password)
    assert hashed.startswith("$argon2")
    assert await passwords.verify(password, hashed)
    assert not await passwords.verify("incorrect", hashed)
    assert not await passwords.verify(password, None)


def test_api_rejects_invalid_tokens_and_redacts_validation_errors(monkeypatch) -> None:
    monkeypatch.setenv("DATAFLOW_JWT_SECRET", secrets.token_urlsafe(48))
    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            response = client.get(
                "/api/v1/users/me",
                headers={"Authorization": "Bearer invalid", "X-Request-ID": "test-request"},
            )
            assert response.status_code == 401
            assert response.json()["error"]["request_id"] == "test-request"
            assert response.headers["WWW-Authenticate"] == "Bearer"
            response = client.post(
                "/api/v1/auth/login",
                json={"email": "invalid", "password": {"secret": "sensitive-value"}},
                headers={"X-Request-ID": "invalid id"},
            )
            assert response.status_code == 422
            assert "sensitive-value" not in response.text
            assert response.headers["X-Request-ID"] != "invalid id"
    finally:
        get_settings.cache_clear()
