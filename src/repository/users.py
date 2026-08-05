from sqlalchemy.orm import Session
from src.database.models import User
from src.schemas import UserModel

async def get_user_by_email(email: str, db: Session) -> User | None:
    return db.query(User).filter(User.email == email).first()

async def create_user(body: UserModel, db: Session) -> User:
    new_user = User(**body.model_dump())
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

async def update_token(user: User, token: str | None, db: Session) -> None:
    user.refresh_token = token
    db.commit()

async def confirmed_email(email: str, db: Session) -> None:
    user = await get_user_by_email(email, db)
    user.confirmed = True
    db.commit()

async def update_avatar(email: str, url: str, db: Session):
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
    user = await get_user_by_email(email, db)

    if user:
        user.password = hashed_password
        db.commit()
        db.refresh(user)

    return user