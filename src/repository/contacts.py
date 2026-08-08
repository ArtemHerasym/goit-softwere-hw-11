from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.sql.functions import current_user

from src.database.models import Contact as ContactModel, User
from src.schemas import Contact as ContactSchema

from datetime import date, timedelta


def create_contact(contact: ContactSchema, db: Session, current_user: User):
    """
    Creates a new contact for the current user.

    :param contact: Contact data to create.
    :type contact: ContactSchema
    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contact.
    :type current_user: User
    :return: The newly created contact.
    :rtype: ContactModel
    """
    new_contact = ContactModel(**contact.model_dump(), user_id=current_user.id)
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)

    return new_contact

def get_contacts(db: Session, current_user: User):
     """
     Retrieves all contacts belonging to the current user.

     :param db: Database session.
     :type db: Session
     :param current_user: User whose contacts are retrieved.
     :type current_user: User
     :return: List of contacts belonging to the current user.
     :rtype: list[ContactModel]
     """
     return db.query(ContactModel).filter(ContactModel.user_id == current_user.id).all()


def read_contact(contact_id: int, db: Session, current_user: User):
    """
    Retrieves a contact by ID belonging to the current user.

    :param contact_id: ID of the contact to retrieve.
    :type contact_id: int
    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contact.
    :type current_user: User
    :return: The requested contact, or None if it does not exist.
    :rtype: ContactModel | None
    """
    return (
        db.query(ContactModel)
        .filter(ContactModel.id == contact_id, ContactModel.user_id == current_user.id)
        .first()
    )


def update_contact(contact_id: int, updated_contact: ContactSchema, db: Session, current_user: User):
    """
    Updates contact belonging to the current user.

    :param contact_id: ID of the contact to update.
    :type contact_id: int
    :param updated_contact: Contact data to update.
    :type updated_contact: ContactSchema
    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contact.
    :type current_user: User
    :return: Updated contact, or None if it does not exist.
    :rtype: ContactModel | None
    """
    existing_contact = read_contact(contact_id, db, current_user)
    if existing_contact is None:
        return None

    for key, value in updated_contact.model_dump().items():
        setattr(existing_contact, key, value)
    db.commit()
    db.refresh(existing_contact)
    return existing_contact

def delete_contact(contact_id: int, db: Session, current_user: User):
    """
    Deletes a contact belonging to the current user.

    :param contact_id: ID of the contact to delete.
    :type contact_id: int
    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contact.
    :type current_user: User
    :return: The deleted contact, or None if it does not exist.
    :rtype: ContactModel | None
    """
    contact = read_contact(contact_id, db, current_user)
    if not contact:
        return None
    db.delete(contact)
    db.commit()
    return contact

def search_contacts(query: str, db: Session, current_user: User):
    """
    Searches the current user's contacts by first name, last name, or email.

    :param query: Search text used to find matching contacts.
    :type query: str
    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contacts.
    :type current_user: User
    :return: List of contacts matching the search query.
    :rtype: list[ContactModel]
    """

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
    """
    Returns the contact's birthday adjusted to the specified year.

    :param birth_date: Original birth date of the contact.
    :type birth_date: date
    :param year: Year to use for the birthday.
    :type year: int
    :return: Birthday date adjusted to the specified year.
    :rtype: date
    """
    try:
        return birth_date.replace(year=year)
    except ValueError:
        return date(year=year, month=3, day=1)

def get_upcoming_birthdays(
    db: Session,
    current_user: User,
):
    """
    Returns contacts belonging to the current user whose birthdays occur within the next 7 days.

    :param db: Database session.
    :type db: Session
    :param current_user: User who owns the contacts.
    :type current_user: User
    :return: List of contacts with birthdays within the next 7 days.
    :rtype: list[ContactModel]
    """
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