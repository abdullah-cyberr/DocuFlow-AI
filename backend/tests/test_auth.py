
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.user import User
from app.core.security import create_access_token
import jwt
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings


def test_register_user(client: TestClient):
    """Verify that a new user can register successfully."""

    email = f"pytest-{uuid4().hex}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Pytest Registration",
            "password": "Pytest-Password-123!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == email
    assert data["role"] == "member"
    assert data["is_active"] is True
    assert "hashed_password" not in data


def test_login_with_invalid_credentials(client: TestClient):
    """Verify that incorrect credentials are rejected."""

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "pytest-invalid@example.com",
            "password": "Wrong-Password-123!",
        },
    )

    assert response.status_code == 401


def test_profile_without_token(client: TestClient):
    """Verify that unauthenticated profile access is rejected."""

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_profile_with_invalid_token(client: TestClient):
    """Verify that invalid JWT tokens are rejected."""

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid.fake.token",
        },
    )

    assert response.status_code == 401


def test_registration_rejects_role_injection(client: TestClient):
    """Verify that registration cannot assign privileged roles."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"pytest-role-{uuid4().hex}@example.com",
            "full_name": "Pytest Role Injection",
            "password": "Pytest-Password-123!",
            "role": "admin",
        },
    )

    assert response.status_code == 422



def test_register_duplicate_email(client: TestClient):
    """Verify that duplicate email registration is rejected."""

    email = f"pytest-duplicate-{uuid4().hex}@example.com"

    payload = {
        "email": email,
        "full_name": "Duplicate Registration",
        "password": "Pytest-Password-123!",
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_login_with_valid_credentials(client: TestClient):
    """Verify that valid credentials produce an access token."""

    email = f"pytest-login-{uuid4().hex}@example.com"
    password = "Pytest-Password-123!"

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Pytest Login User",
            "password": password,
        },
    )

    assert registration_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200

    token_data = login_response.json()

    assert token_data["token_type"] == "bearer"
    assert isinstance(token_data["access_token"], str)
    assert len(token_data["access_token"]) > 0


def test_inactive_user_cannot_login_or_access_profile(
    client: TestClient,
    db_session,
):
    """Verify that inactive accounts cannot authenticate or access protected APIs."""

    email = f"pytest-inactive-{uuid4().hex}@example.com"
    password = "Pytest-Password-123!"

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Pytest Inactive User",
            "password": password,
        },
    )

    assert registration_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    user = db_session.scalar(
        select(User).where(User.email == email)
    )

    assert user is not None

    user.is_active = False
    db_session.flush()

    inactive_login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert inactive_login_response.status_code == 403

    profile_response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert profile_response.status_code == 403


def test_profile_with_invalid_uuid_subject(client: TestClient):
    """Verify that JWT tokens with malformed UUID subjects are rejected."""

    token = create_access_token(
        subject="not-a-valid-uuid",
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_profile_with_nonexistent_user(client: TestClient):
    """Verify that valid JWTs for nonexistent users are rejected."""

    token = create_access_token(
        subject=str(uuid4()),
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_profile_with_non_string_jwt_subject(client: TestClient):
    """Verify that JWT tokens with non-string subjects are rejected."""

    settings = get_settings()

    token = jwt.encode(
        {"sub": 123},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 401


def test_profile_with_valid_token(client: TestClient):
    """Verify that an active authenticated user can access their profile."""

    email = f"pytest-profile-{uuid4().hex}@example.com"

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Pytest Profile User",
            "password": "Pytest-Password-123!",
        },
    )

    assert registration_response.status_code == 201

    user_data = registration_response.json()

    token = create_access_token(
        subject=user_data["id"],
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["id"] == user_data["id"]
    assert response.json()["email"] == email


def test_registration_handles_integrity_error(
    client: TestClient,
    db_session,
    monkeypatch,
):
    """Verify that registration rolls back and returns 409 on IntegrityError."""

    def raise_integrity_error():
        raise IntegrityError(
            "INSERT",
            {},
            Exception("Simulated unique constraint violation"),
        )

    monkeypatch.setattr(
        db_session,
        "commit",
        raise_integrity_error,
    )

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"pytest-integrity-{uuid4().hex}@example.com",
            "full_name": "Pytest Integrity User",
            "password": "Pytest-Password-123!",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "An account with this email already exists."
    )
