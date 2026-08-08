import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app
from src.database.db import get_db
from src.database.models import User
from src.services.auth import auth_service


client = TestClient(app)


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture
def current_user():
    return User(
        id=1,
        email="john@example.com",
        confirmed=True,
    )


@pytest.fixture
def override_dependencies(mock_db, current_user):
    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[auth_service.get_current_user] = lambda: current_user

    yield

    app.dependency_overrides.clear()

def test_read_users_me(
    override_dependencies,
):
    response = client.get("/api/users/me")

    assert response.status_code == 200
    assert response.json()["email"] == "john@example.com"

def test_update_avatar_user(
    override_dependencies,
    current_user,
    mock_db,
):
    avatar_url = "https://example.com/avatar.jpg"

    with (
        patch("src.routes.users.cloudinary.config") as mock_config,
        patch(
            "src.routes.users.cloudinary.uploader.upload",
            return_value={"version": 123},
        ) as mock_upload,
        patch("src.routes.users.cloudinary.CloudinaryImage") as mock_image,
        patch(
            "src.routes.users.repository_users.update_avatar",
            new=AsyncMock(
                return_value={
                    "id": 1,
                    "email": "john@example.com",
                    "avatar": avatar_url,
                }
            ),
        ) as mock_update_avatar,
    ):
        mock_image.return_value.build_url.return_value = avatar_url

        response = client.patch(
            "/api/users/avatar",
            files={
                "file": (
                    "avatar.png",
                    b"fake image",
                    "image/png",
                )
            },
        )

    assert response.status_code == 200
    assert response.json()["avatar"] == avatar_url

    mock_config.assert_called_once()
    mock_upload.assert_called_once()
    mock_update_avatar.assert_awaited_once_with(
        current_user.email,
        avatar_url,
        mock_db,
    )