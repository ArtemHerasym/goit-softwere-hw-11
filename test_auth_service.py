import asyncio
from fastapi import HTTPException
from sqlalchemy.sql.functions import user

from src.services.auth import auth_service

async def main():
    data = {"sub": "test@example.com"}

    access_token = await auth_service.create_access_token(data)
    refresh_token = await auth_service.create_refresh_token(data)

    email = await auth_service.decode_refresh_token(refresh_token)
    print("Decoded email:", email)

    try:
        await auth_service.decode_refresh_token(access_token)
    except HTTPException as e:
        print("Rejected access token:", e.status_code, e.detail)

asyncio.run(main())


