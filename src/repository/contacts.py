from sqlalchemy.orm import Session
from sqlalchemy import or_

from src.database.models import Contact as ContactModel
from src.schemas import Contact as ContactSchema

from datetime import date, timedelta


def create_contact(contact: ContactSchema, db: Session):
    new_contact = ContactModel(**contact.model_dump())
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)

    return new_contact

def get_contacts(db: Session):
    return db.query(ContactModel).all()


def read_contact(contact_id: int, db: Session):
    return (
        db.query(ContactModel)
        .filter(ContactModel.id == contact_id)
        .first()
    )


def update_contact(contact_id: int, updated_contact: ContactSchema, db: Session):
    existing_contact = read_contact(contact_id, db)
    if existing_contact is None:
        return None

    for key, value in updated_contact.model_dump().items():
        setattr(existing_contact, key, value)
    db.commit()
    db.refresh(existing_contact)
    return existing_contact

def delete_contact(contact_id: int, db: Session):
    contact = read_contact(contact_id, db)
    if not contact:
        return None
    db.delete(contact)
    db.commit()
    return contact

def search_contacts(query: str, db: Session):
    search_pattern = f"%{query}%"

    return (
        db.query(ContactModel)
        .filter(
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

def get_upcoming_birthdays(db: Session):
    today = date.today()
    end_date = today + timedelta(days=7)
    contacts = db.query(ContactModel).all()
    upcoming_birthdays = []
    for contact in contacts:
        birth_date = contact.birth_date

        next_birthday = date(
            today.year,
            birth_date.month,
            birth_date.day,
        )
        if next_birthday < today:
            next_birthday = birthday_in_day(
                contact.birth_date,
                today.year + 1,
            )

        if today < next_birthday < end_date:
            upcoming_birthdays.append(contact)

    return upcoming_birthdays