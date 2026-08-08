from sqlalchemy.orm import Session
from src.database.models import User
from src.schemas import UserModel

async def get_user_by_email(email: str, db: Session) -> User | None:
    """
    Retrieves a user by email.

    :param email: User's email.
    :type email: str
    :param db: Database session.
    :type db: Session
    :return: The user with the specified email, or None if not found.
    :rtype: User | None
    """
    return db.query(User).filter(User.email == email).first()

async def create_user(body: UserModel, db: Session) -> User:
    """
    Creates a new user.

    :param body: Data for creating the new user.
    :type body: UserModel
    :param db: Database session.
    :type db: Session
    :return: The newly created user.
    :rtype: User
    """
    new_user = User(**body.model_dump())
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

async def update_token(user: User, token: str | None, db: Session) -> None:
    """
    Updates the user's refresh token.

    :param user: User whose refresh token will be updated.
    :type user: User
    :param token: New refresh token, or None to remove it.
    :type token: str | None
    :param db: Database session.
    :type db: Session
    :return: None.
    :rtype: None
    """
    user.refresh_token = token
    db.commit()

async def confirmed_email(email: str, db: Session) -> None:
    """
    Marks the user as confirmed.

    :param email: User's email.
    :type email: str
    :param db: Database session.
    :type db: Session
    :return: None.
    :rtype: None
    """
    user = await get_user_by_email(email, db)
    user.confirmed = True
    db.commit()

async def update_avatar(email: str, url: str, db: Session):
    """
    Updates the user's avatar.

    :param email: User's email.
    :type email: str
    :param url: User's avatar.
    :type url: str
    :param db: Database session.
    :type db: Session
    :return: The user with the updated avatar.
    :rtype: User
    """
    user = await get_user_by_email(email, db)

    user.avatar = url
    db.commit()
    db.refresh(user)

    return user

async def update_password(
    email: str,
    hashed_password: str,
    db: Session,
):
    """
    Updates user's password.

    :param email: User's email.
    :type email: str
    :param hashed_password: New hashed password for the user.
    :type hashed_password: str
    :param db: Database session.
    :type db: Session
    :return: The updated user, or None if the user does not exist.
    :rtype: User | None
    """
    user = await get_user_by_email(email, db)

    if user:
        user.password = hashed_password
        db.commit()
        db.refresh(user)

    return user