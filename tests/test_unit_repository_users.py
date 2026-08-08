import unittest
from unittest.mock import MagicMock, AsyncMock, patch
from sqlalchemy.orm import Session
from src.schemas import UserModel

from src.database.models import User
from src.repository.users import (
    get_user_by_email,
    create_user,
    update_token,
    confirmed_email,
    update_avatar,
    update_password,
    )


class TestUsers(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.session = MagicMock(spec=Session)

    async def test_get_user_by_email_found(self):
        user = User(
            id=1,
            email="john@example.com",
        )

        self.session.query().filter().first.return_value = user

        result = await get_user_by_email(
            user.email,
            self.session,
        )

        self.assertEqual(result, user)

    async def test_get_user_by_email_not_found(self):
        self.session.query().filter().first.return_value = None
        result = await get_user_by_email(
            "missing@example.com",
            self.session,
        )
        self.assertIsNone(result)

    async def test_create_user(self):
        body = MagicMock(spec=UserModel)
        body.model_dump.return_value = {
            "email": "john@example.com",
            "password": "hashed_password",
        }
        result = await create_user(
            body,
            self.session,
        )
        self.assertEqual(result.email, body.model_dump.return_value["email"])
        self.session.add.assert_called_once_with(result)
        self.session.commit.assert_called_once()
        self.session.refresh.assert_called_once_with(result)

    async def test_update_token(self):
        user = User(
            id=1,
            email="john@example.com",
            refresh_token="old_token",
        )
        await update_token(
            user,
            "new_token",
            self.session,
        )
        self.assertEqual(user.refresh_token, "new_token")
        self.session.commit.assert_called_once()

    async def test_confirmed_email(self):
        user = User(
            id=1,
            email="john@example.com",
            confirmed=False,
        )
        with patch(
                "src.repository.users.get_user_by_email",
                new=AsyncMock(return_value=user),
        ):
            await confirmed_email(
                user.email,
                self.session,
            )
        self.assertEqual(user.confirmed, True)
        self.session.commit.assert_called_once()

    async def test_update_avatar(self):
        user = User(
            id=1,
            email="john@example.com",
            avatar="old_avatar.jpg",
        )
        with patch(
                "src.repository.users.get_user_by_email",
                new=AsyncMock(return_value=user),
        ):
            result = await update_avatar(
                user.email,
                "new_avatar.jpg",
                self.session,
            )
        self.assertEqual(result.avatar, "new_avatar.jpg")
        self.assertEqual(result, user)
        self.session.commit.assert_called_once()
        self.session.refresh.assert_called_once_with(result)

    async def test_update_password_success(self):
        user = User(
            id=1,
            email="john@example.com",
            password="old_hash",
        )
        with patch(
                "src.repository.users.get_user_by_email",
                new=AsyncMock(return_value=user),
        ):
            result = await update_password(
                user.email,
                "new_hash",
                self.session,
            )
        self.assertEqual(user.password, "new_hash")
        self.assertEqual(result, user)
        self.session.commit.assert_called_once()
        self.session.refresh.assert_called_once_with(user)

    async def test_update_password_not_found(self):
        with patch(
                "src.repository.users.get_user_by_email",
                new=AsyncMock(return_value=None),
        ):
            result = await update_password(
                "missing@example.com",
                "new_hash",
                self.session,
            )
        self.assertIsNone(result)
        self.session.commit.assert_not_called()
        self.session.refresh.assert_not_called()