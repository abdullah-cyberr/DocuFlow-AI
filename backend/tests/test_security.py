
from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_is_not_plaintext():
    password = "Secure-Test-Password-123!"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2")


def test_correct_password_is_verified():
    password = "Secure-Test-Password-123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_wrong_password_is_rejected():
    hashed = hash_password("Correct-Password-123!")

    assert verify_password(
        "Wrong-Password-123!",
        hashed,
    ) is False


def test_access_token_creation_and_decoding():
    token = create_access_token(
        subject="security-test-user"
    )

    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "security-test-user"
    assert "exp" in payload


def test_expired_access_token_is_rejected():
    token = create_access_token(
        subject="security-test-user",
        expires_delta=timedelta(seconds=-1),
    )

    assert decode_access_token(token) is None


def test_invalid_token_signature_is_rejected():
    settings = get_settings()

    token = jwt.encode(
        {"sub": "security-test-user"},
        "incorrect-test-secret-for-docuflow-tests",
        algorithm=settings.jwt_algorithm,
    )

    assert decode_access_token(token) is None


def test_token_without_subject_is_rejected():
    settings = get_settings()

    token = jwt.encode(
        {"purpose": "test"},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    assert decode_access_token(token) is None


def test_token_with_non_string_subject_is_rejected():
    settings = get_settings()

    token = jwt.encode(
        {"sub": 123},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    assert decode_access_token(token) is None


def test_malformed_token_is_rejected():
    assert decode_access_token("not-a-valid-jwt") is None
