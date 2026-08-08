import sys
from pathlib import Path
import unittest
import pickle
from unittest.mock import MagicMock, AsyncMock, patch

from fastapi import HTTPException
from jose import JWTError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.database.models import User
from src.services.auth import auth_service

class TestAuthService(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.user = User(
            id=1,
            email="john@example.com",
            password="hashed_password",
            confirmed=True,
        )

    def test_verify_password(self):
        with patch.object(
            auth_service.pwd_context,
            "verify",
            return_value=True,
        ) as mock_verify:
            result = auth_service.verify_password(
                "password",
                "hashed",
            )

        self.assertTrue(result)
        mock_verify.assert_called_once_with(
            "password",
            "hashed",
        )


    def test_get_password_hash(self):
        with patch.object(
            auth_service.pwd_context,
            "hash",
            return_value="hashed",
        ) as mock_hash:
            result = auth_service.get_password_hash(
                "password"
            )

        self.assertEqual(result, "hashed")
        mock_hash.assert_called_once_with("password")

    async def test_create_access_token_default_expiration(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="access-token",
        ) as mock_encode:
            result = await auth_service.create_access_token(
                {"sub": self.user.email}
            )

        self.assertEqual(result, "access-token")

        payload = mock_encode.call_args.args[0]
        self.assertEqual(payload["sub"], self.user.email)
        self.assertEqual(payload["scope"], "access_token")


    async def test_create_access_token_custom_expiration(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="access-token",
        ):
            result = await auth_service.create_access_token(
                {"sub": self.user.email},
                expires_delta=60,
            )

        self.assertEqual(result, "access-token")

    async def test_create_refresh_token_default_expiration(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="refresh-token",
        ) as mock_encode:
            result = await auth_service.create_refresh_token(
                {"sub": self.user.email}
            )

        self.assertEqual(result, "refresh-token")

        payload = mock_encode.call_args.args[0]
        self.assertEqual(payload["scope"], "refresh_token")


    async def test_create_refresh_token_custom_expiration(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="refresh-token",
        ):
            result = await auth_service.create_refresh_token(
                {"sub": self.user.email},
                expires_delta=60,
            )

        self.assertEqual(result, "refresh-token")

    async def test_decode_refresh_token_success(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "sub": self.user.email,
                "scope": "refresh_token",
            },
        ):
            result = await auth_service.decode_refresh_token(
                "token"
            )

        self.assertEqual(result, self.user.email)


    async def test_decode_refresh_token_invalid_scope(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "sub": self.user.email,
                "scope": "access_token",
            },
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.decode_refresh_token("token")

        self.assertEqual(error.exception.status_code, 401)


    async def test_decode_refresh_token_missing_email(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "scope": "refresh_token",
            },
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.decode_refresh_token("token")

        self.assertEqual(error.exception.status_code, 401)


    async def test_decode_refresh_token_invalid_jwt(self):
        with patch(
            "src.services.auth.jwt.decode",
            side_effect=JWTError,
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.decode_refresh_token("token")

        self.assertEqual(error.exception.status_code, 401)

    def test_create_email_token(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="email-token",
        ):
            result = auth_service.create_email_token(
                {"sub": self.user.email}
            )

        self.assertEqual(result, "email-token")


    async def test_get_email_from_token_success(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={"sub": self.user.email},
        ):
            result = await auth_service.get_email_from_token(
                "token"
            )

        self.assertEqual(result, self.user.email)


    async def test_get_email_from_token_missing_email(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={},
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_email_from_token("token")

        self.assertEqual(error.exception.status_code, 422)


    async def test_get_email_from_token_invalid_jwt(self):
        with patch(
            "src.services.auth.jwt.decode",
            side_effect=JWTError,
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_email_from_token("token")

        self.assertEqual(error.exception.status_code, 422)

    async def test_get_current_user_invalid_scope(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "sub": self.user.email,
                "scope": "refresh_token",
            },
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_current_user(
                    "token",
                    MagicMock(),
                )

        self.assertEqual(error.exception.status_code, 401)


    async def test_get_current_user_invalid_jwt(self):
        with patch(
            "src.services.auth.jwt.decode",
            side_effect=JWTError,
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_current_user(
                    "token",
                    MagicMock(),
                )

        self.assertEqual(error.exception.status_code, 401)

    async def test_get_current_user_from_cache(self):
        db = MagicMock()

        with (
            patch(
                "src.services.auth.jwt.decode",
                return_value={
                    "sub": self.user.email,
                    "scope": "access_token",
                },
            ),
            patch.object(
                auth_service.r,
                "get",
                return_value=b"cached-user",
            ),
            patch(
                "src.services.auth.pickle.loads",
                return_value=self.user,
            ),
        ):
            result = await auth_service.get_current_user(
                "token",
                db,
            )

        self.assertEqual(result, self.user)

    async def test_get_current_user_not_found(self):
        db = MagicMock()

        with (
            patch(
                "src.services.auth.jwt.decode",
                return_value={
                    "sub": self.user.email,
                    "scope": "access_token",
                },
            ),
            patch.object(
                auth_service.r,
                "get",
                return_value=None,
            ),
            patch(
                "src.services.auth.repository_users.get_user_by_email",
                new=AsyncMock(return_value=None),
            ),
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_current_user(
                    "token",
                    db,
                )

        self.assertEqual(error.exception.status_code, 401)

    async def test_get_current_user_from_database(self):
        db = MagicMock()

        with (
            patch(
                "src.services.auth.jwt.decode",
                return_value={
                    "sub": self.user.email,
                    "scope": "access_token",
                },
            ),
            patch.object(
                auth_service.r,
                "get",
                return_value=None,
            ),
            patch.object(
                auth_service.r,
                "set",
            ) as mock_set,
            patch(
                "src.services.auth.repository_users.get_user_by_email",
                new=AsyncMock(return_value=self.user),
            ),
            patch(
                "src.services.auth.pickle.dumps",
                return_value=b"user-data",
            ),
        ):
            result = await auth_service.get_current_user(
                "token",
                db,
            )

        self.assertEqual(result, self.user)
        mock_set.assert_called_once_with(
            f"user:{self.user.email}",
            b"user-data",
            ex=900,
        )

    def test_create_password_reset_token(self):
        with patch(
            "src.services.auth.jwt.encode",
            return_value="reset-token",
        ) as mock_encode:
            result = auth_service.create_password_reset_token(
                self.user.email
            )

        self.assertEqual(result, "reset-token")

        payload = mock_encode.call_args.args[0]
        self.assertEqual(payload["sub"], self.user.email)
        self.assertEqual(payload["scope"], "password_reset")

    async def test_get_email_from_reset_token_success(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "sub": self.user.email,
                "scope": "password_reset",
            },
        ):
            result = await auth_service.get_email_from_reset_token(
                "token"
            )

        self.assertEqual(result, self.user.email)


    async def test_get_email_from_reset_token_invalid_scope(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "sub": self.user.email,
                "scope": "access_token",
            },
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_email_from_reset_token(
                    "token"
                )

        self.assertEqual(error.exception.status_code, 422)


    async def test_get_email_from_reset_token_missing_email(self):
        with patch(
            "src.services.auth.jwt.decode",
            return_value={
                "scope": "password_reset",
            },
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_email_from_reset_token(
                    "token"
                )

        self.assertEqual(error.exception.status_code, 422)


    async def test_get_email_from_reset_token_invalid_jwt(self):
        with patch(
            "src.services.auth.jwt.decode",
            side_effect=JWTError,
        ):
            with self.assertRaises(HTTPException) as error:
                await auth_service.get_email_from_reset_token(
                    "token"
                )

        self.assertEqual(error.exception.status_code, 422)