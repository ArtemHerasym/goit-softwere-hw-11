import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from fastapi_mail.errors import ConnectionErrors
from pydantic import EmailStr

from src.services.auth import auth_service

load_dotenv()

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT")),
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_FROM_NAME="Contacts API",
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
    TEMPLATE_FOLDER=Path(__file__).parent / "templates",
)


async def send_email(email: EmailStr, host: str):
    try:
        token_verification = auth_service.create_email_token(
            {"sub": email}
        )

        message = MessageSchema(
            subject="Confirm your email",
            recipients=[email],
            template_body={
                "host": host,
                "token": token_verification,
            },
            subtype=MessageType.html,
        )

        fm = FastMail(conf)

        await fm.send_message(
            message,
            template_name="email_template.html",
        )

    except ConnectionErrors as error:
        print(error)

async def send_password_reset_email(email: EmailStr, host: str):
    try:
        token = auth_service.create_password_reset_token(email)

        message = MessageSchema(
            subject="Reset your password",
            recipients=[email],
            template_body={
                "host": host,
                "token": token,
            },
            subtype=MessageType.html,
        )

        fm = FastMail(conf)

        await fm.send_message(
            message,
            template_name="password_reset.html",
        )

    except ConnectionErrors as error:
        print(error)