from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.sql.functions import current_user

from src.database.models import Contact as ContactModel, User
from src.schemas import Contact as ContactSchema

from datetime import date, timedelta


def create_contact(contact: ContactSchema, db: Session, current_user: User):
    new_contact = ContactModel(**contact.model_dump(), user_id=current_user.id)
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)

    return new_contact

def get_contacts(db: Session, current_user: User):
    return db.query(ContactModel).filter(ContactModel.user_id == current_user.id).all()


def read_contact(contact_id: int, db: Session, current_user: User):
    return (
        db.query(ContactModel)
        .filter(ContactModel.id == contact_id, ContactModel.user_id == current_user.id)
        .first()
    )


def update_contact(contact_id: int, updated_contact: ContactSchema, db: Session, current_user: User):
    existing_contact = read_contact(contact_id, db, current_user)
    if existing_contact is None:
        return None

    for key, value in updated_contact.model_dump().items():
        setattr(existing_contact, key, value)
    db.commit()
    db.refresh(existing_contact)
    return existing_contact

def delete_contact(contact_id: int, db: Session, current_user: User):
    contact = read_contact(contact_id, db, current_user)
    if not contact:
        return None
    db.delete(contact)
    db.commit()
    return contact

def search_contacts(query: str, db: Session, current_user: User):
    search_pattern = f"%{query}%"

    return (
        db.query(ContactModel)
        .filter(
            ContactModel.user_id == current_user.id,
            or_(
            ContactModel.first_name.ilike(search_pattern),
            ContactModel.last_name.ilike(search_pattern),
            ContactModel.email.ilike(search_pattern),
                )
               )
        .all()
    )

def birthday_in_day(birth_date: date, year:int):
    try:
        return birth_date.replace(year=year)
    except ValueError:
        return date(year=year, month=3, day=1)

def get_upcoming_birthdays(
    db: Session,
    current_user: User,
):
    today = date.today()
    end_date = today + timedelta(days=7)

    contacts = (
        db.query(ContactModel)
        .filter(ContactModel.user_id == current_user.id)
        .all()
    )

    upcoming_birthdays = []

    for contact in contacts:
        birth_date = contact.birth_date

        next_birthday = birthday_in_day(
            birth_date,
            today.year,
        )

        if next_birthday < today:
            next_birthday = birthday_in_day(
                birth_date,
                today.year + 1,
            )

        if today <= next_birthday <= end_date:
            upcoming_birthdays.append(contact)

    return upcoming_birthdays