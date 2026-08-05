from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from src.database.db import get_db
from src.database.models import User
from src.repository import users as repository_users
import os
from dotenv import load_dotenv
import pickle
import redis

load_dotenv()

class Auth:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    SECRET_KEY = os.getenv("SECRET_KEY")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")

    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY is not configured")

    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
    r = redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        db=0,
    )

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self.pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return self.pwd_context.hash(password)

    async def create_access_token(self, data: dict, expires_delta: int | None = None) -> str:
        to_encode = data.copy()
        now = datetime.now(timezone.utc)
        if expires_delta:
            expire = now + timedelta(seconds=expires_delta)
        else:
            expire = now + timedelta(minutes=15)
        to_encode.update({"iat": now, "exp": expire, "scope": 'access_token'})
        jwt_token = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return jwt_token

    async def create_refresh_token(self, data: dict, expires_delta: int | None = None) -> str:
        to_encode = data.copy()
        now = datetime.now(timezone.utc)
        if expires_delta:
            expire = now + timedelta(seconds=expires_delta)
        else:
            expire = now + timedelta(days=7)
        to_encode.update({"iat": now, "exp": expire, "scope": 'refresh_token'})
        jwt_token = jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        return jwt_token

    async def decode_refresh_token(self, refresh_token: str) -> str:
        try:
            payload = jwt.decode(refresh_token,
                                 self.SECRET_KEY,
                                 algorithms=[self.ALGORITHM]
                                 )

            if payload.get("scope") != 'refresh_token':
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token scope",
                )
            email = payload.get("sub")
            if email is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token data",
                )
            return email
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

    def create_email_token(self, data: dict) -> str:
        to_encode = data.copy()

        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=7)

        to_encode.update({
            "iat": now,
            "exp": expire
        })

        return jwt.encode(
            to_encode,
            self.SECRET_KEY,
            algorithm=self.ALGORITHM
        )

    async def get_email_from_token(self, token: str) -> str:
        try:
            payload = jwt.decode(
                token,
                self.SECRET_KEY,
                algorithms=[self.ALGORITHM]
            )

            email = payload.get("sub")

            if email is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid token for email verification"
                )

            return email

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid token for email verification"
            )

    async def get_current_user(
            self,
            token: str = Depends(oauth2_scheme),
            db: Session = Depends(get_db)
            )->User:
        try:
            payload = jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
            if payload.get("scope") != 'access_token':
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token scope",
                )
            email = payload.get('sub')
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )
        cache_key = f"user:{email}"

        cached_user = self.r.get(cache_key)

        if cached_user is not None:
            return pickle.loads(cached_user)

        user = await repository_users.get_user_by_email(email, db)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token data",
            )

        self.r.set(
            cache_key,
            pickle.dumps(user),
            ex=900,
        )

        return user

    def create_password_reset_token(self, email: str) -> str:
        now = datetime.now(timezone.utc)
        expire = now + timedelta(minutes=30)

        payload = {
            "sub": email,
            "iat": now,
            "exp": expire,
            "scope": "password_reset",
        }

        return jwt.encode(
            payload,
            self.SECRET_KEY,
            algorithm=self.ALGORITHM,
        )

    async def get_email_from_reset_token(self, token: str) -> str:
        try:
            payload = jwt.decode(
                token,
                self.SECRET_KEY,
                algorithms=[self.ALGORITHM],
            )

            if payload.get("scope") != "password_reset":
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid password reset token",
                )

            email = payload.get("sub")

            if not email:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid password reset token",
                )

            return email

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid or expired password reset token",
            )

auth_service = Auth()