import sys
from pathlib import Path
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app
from src.database.db import get_db
from src.database.models import User


client = TestClient(app)


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture
def override_db(mock_db):
    app.dependency_overrides[get_db] = lambda: mock_db

    yield

    app.dependency_overrides.clear()


@pytest.fixture
def user():
    return User(
        id=1,
        email="john@example.com",
        password="hashed_password",
        confirmed=True,
        created_at=datetime.now(),
    )

def test_signup_success(override_db, user):
    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "src.routes.auth.auth_service.get_password_hash",
            return_value="hashed_password",
        ),
        patch(
            "src.routes.auth.repository_users.create_user",
            new=AsyncMock(return_value=user),
        ),
        patch("src.routes.auth.send_email") as mock_send_email,
    ):
        response = client.post(
            "/api/auth/signup",
            json={
                "email": "john@example.com",
                "password": "secret12",
            },
        )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "john@example.com"
    mock_send_email.assert_called_once()

def test_signup_existing_user(override_db, user):
    with patch(
        "src.routes.auth.repository_users.get_user_by_email",
        new=AsyncMock(return_value=user),
    ):
        response = client.post(
            "/api/auth/signup",
            json={
                "email": "john@example.com",
                "password": "secret12",
            },
        )

    assert response.status_code == 409
    assert response.json()["detail"] == "User already exists"

def test_login_user_not_found(override_db):
    with patch(
        "src.routes.auth.repository_users.get_user_by_email",
        new=AsyncMock(return_value=None),
    ):
        response = client.post(
            "/api/auth/login",
            data={
                "username": "missing@example.com",
                "password": "secret12",
            },
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email"

def test_login_email_not_confirmed(override_db, user):
    user.confirmed = False

    with patch(
        "src.routes.auth.repository_users.get_user_by_email",
        new=AsyncMock(return_value=user),
    ):
        response = client.post(
            "/api/auth/login",
            data={
                "username": user.email,
                "password": "secret12",
            },
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Email not confirmed"

def test_login_invalid_password(override_db, user):
    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.auth_service.verify_password",
            return_value=False,
        ),
    ):
        response = client.post(
            "/api/auth/login",
            data={
                "username": user.email,
                "password": "wrongpass",
            },
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid password"

def test_login_success(override_db, user):
    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.auth_service.verify_password",
            return_value=True,
        ),
        patch(
            "src.routes.auth.auth_service.create_access_token",
            new=AsyncMock(return_value="access-token"),
        ),
        patch(
            "src.routes.auth.auth_service.create_refresh_token",
            new=AsyncMock(return_value="refresh-token"),
        ),
        patch(
            "src.routes.auth.repository_users.update_token",
            new=AsyncMock(),
        ),
    ):
        response = client.post(
            "/api/auth/login",
            data={
                "username": user.email,
                "password": "secret12",
            },
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "access-token"
    assert response.json()["refresh_token"] == "refresh-token"

def test_refresh_token_success(override_db, user):
    user.refresh_token = "old-refresh-token"

    with (
        patch(
            "src.routes.auth.auth_service.decode_refresh_token",
            new=AsyncMock(return_value=user.email),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.auth_service.create_access_token",
            new=AsyncMock(return_value="new-access-token"),
        ),
        patch(
            "src.routes.auth.auth_service.create_refresh_token",
            new=AsyncMock(return_value="new-refresh-token"),
        ),
        patch(
            "src.routes.auth.repository_users.update_token",
            new=AsyncMock(),
        ),
    ):
        response = client.get(
            "/api/auth/refresh_token",
            headers={"Authorization": "Bearer old-refresh-token"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"] == "new-access-token"
    assert response.json()["refresh_token"] == "new-refresh-token"


def test_refresh_token_user_not_found(override_db):
    with (
        patch(
            "src.routes.auth.auth_service.decode_refresh_token",
            new=AsyncMock(return_value="missing@example.com"),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=None),
        ),
    ):
        response = client.get(
            "/api/auth/refresh_token",
            headers={"Authorization": "Bearer bad-token"},
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid refresh token"


def test_refresh_token_mismatch(override_db, user):
    user.refresh_token = "stored-token"

    with (
        patch(
            "src.routes.auth.auth_service.decode_refresh_token",
            new=AsyncMock(return_value=user.email),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.repository_users.update_token",
            new=AsyncMock(),
        ) as mock_update_token,
    ):
        response = client.get(
            "/api/auth/refresh_token",
            headers={"Authorization": "Bearer different-token"},
        )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid refresh token"
    mock_update_token.assert_awaited_once()


def test_confirmed_email_user_not_found(override_db):
    with (
        patch(
            "src.routes.auth.auth_service.get_email_from_token",
            new=AsyncMock(return_value="missing@example.com"),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=None),
        ),
    ):
        response = client.get("/api/auth/confirmed_email/test-token")

    assert response.status_code == 400
    assert response.json()["detail"] == "Verification error"


def test_confirmed_email_already_confirmed(override_db, user):
    user.confirmed = True

    with (
        patch(
            "src.routes.auth.auth_service.get_email_from_token",
            new=AsyncMock(return_value=user.email),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
    ):
        response = client.get("/api/auth/confirmed_email/test-token")

    assert response.status_code == 200
    assert response.json()["message"] == "Your email is already confirmed"


def test_confirmed_email_success(override_db, user, mock_db):
    user.confirmed = False

    with (
        patch(
            "src.routes.auth.auth_service.get_email_from_token",
            new=AsyncMock(return_value=user.email),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.repository_users.confirmed_email",
            new=AsyncMock(),
        ) as mock_confirm,
    ):
        response = client.get("/api/auth/confirmed_email/test-token")

    assert response.status_code == 200
    assert response.json()["message"] == "Email confirmed"
    mock_confirm.assert_awaited_once_with(user.email, mock_db)

def test_request_email_already_confirmed(override_db, user):
    user.confirmed = True

    with patch(
        "src.routes.auth.repository_users.get_user_by_email",
        new=AsyncMock(return_value=user),
    ):
        response = client.post(
            "/api/auth/request_email",
            json={"email": user.email},
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Your email is already confirmed"


def test_request_email_unconfirmed(override_db, user):
    user.confirmed = False

    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch("src.routes.auth.send_email") as mock_send_email,
    ):
        response = client.post(
            "/api/auth/request_email",
            json={"email": user.email},
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Check your email for confirmation."
    mock_send_email.assert_called_once()

def test_forgot_password_user_exists(override_db, user):
    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.send_password_reset_email"
        ) as mock_send,
    ):
        response = client.post(
            "/api/auth/forgot-password",
            json={"email": user.email},
        )

    assert response.status_code == 200
    assert "password reset instructions" in response.json()["message"]
    mock_send.assert_called_once()


def test_forgot_password_user_not_found(override_db):
    with (
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=None),
        ),
        patch(
            "src.routes.auth.send_password_reset_email"
        ) as mock_send,
    ):
        response = client.post(
            "/api/auth/forgot-password",
            json={"email": "missing@example.com"},
        )

    assert response.status_code == 200
    mock_send.assert_not_called()

def test_reset_password_success(override_db, user, mock_db):
    with (
        patch(
            "src.routes.auth.auth_service.get_email_from_reset_token",
            new=AsyncMock(return_value=user.email),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=user),
        ),
        patch(
            "src.routes.auth.auth_service.get_password_hash",
            return_value="new-hash",
        ),
        patch(
            "src.routes.auth.repository_users.update_password",
            new=AsyncMock(),
        ) as mock_update_password,
        patch(
            "src.routes.auth.auth_service.r"
        ) as mock_redis,
    ):
        response = client.post(
            "/api/auth/reset-password",
            json={
                "token": "reset-token",
                "new_password": "newpass1",
            },
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Password successfully changed"

    mock_update_password.assert_awaited_once_with(
        user.email,
        "new-hash",
        mock_db,
    )

    mock_redis.delete.assert_called_once_with(
        f"user:{user.email}"
    )


def test_reset_password_user_not_found(override_db):
    with (
        patch(
            "src.routes.auth.auth_service.get_email_from_reset_token",
            new=AsyncMock(return_value="missing@example.com"),
        ),
        patch(
            "src.routes.auth.repository_users.get_user_by_email",
            new=AsyncMock(return_value=None),
        ),
    ):
        response = client.post(
            "/api/auth/reset-password",
            json={
                "token": "reset-token",
                "new_password": "newpass1",
            },
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid password reset request"

