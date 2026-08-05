import os

from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
import cloudinary
import cloudinary.uploader

from src.database.db import get_db
from src.database.models import User
from src.repository import users as repository_users
from src.services.auth import auth_service

router = APIRouter(
    prefix="/users",
    tags=["users"],
)


@router.get("/me")
async def read_users_me(
    current_user: User = Depends(auth_service.get_current_user),
):
    return current_user


@router.patch("/avatar")
async def update_avatar_user(
    file: UploadFile = File(...),
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True,
    )

    result = cloudinary.uploader.upload(
        file.file,
        public_id=f"ContactsAPI/{current_user.id}",
        overwrite=True,
    )

    avatar_url = cloudinary.CloudinaryImage(
        f"ContactsAPI/{current_user.id}"
    ).build_url(
        width=250,
        height=250,
        crop="fill",
        version=result.get("version"),
    )

    user = await repository_users.update_avatar(
        current_user.email,
        avatar_url,
        db,
    )

    return user