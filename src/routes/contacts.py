from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from src.database.db import get_db
from src.schemas import Contact as ContactSchema
from src.repository import contacts as repository_contacts

router = APIRouter(
    prefix="/contacts",
    tags=["contacts"],
)

@router.post("/")
def create_contact(contact: ContactSchema, db: Session = Depends(get_db)):
    return repository_contacts.create_contact(contact, db)

@router.get("/")
def get_contacts(db: Session = Depends(get_db)):
    return repository_contacts.get_contacts(db)

@router.get("/search")
def search_contact(query: str, db: Session = Depends(get_db)):
    contacts = repository_contacts.search_contacts(query, db)
    if not contacts:
        return []
    return contacts

@router.get("/birthdays")
def get_upcoming_birthdays(db: Session = Depends(get_db)):
    contacts = repository_contacts.get_upcoming_birthdays(db)
    if not contacts:
        return []
    return contacts


@router.get("/{contact_id}")
def read_contact(
    contact_id: int,
    db: Session = Depends(get_db),
):
    contact = repository_contacts.read_contact(contact_id, db)

    if contact is None:
        raise HTTPException(
            status_code=404,
            detail="Contact not found",
        )

    return contact

@router.put("/{contact_id}")
def update_contact(contact_id: int, updated_contact: ContactSchema, db: Session = Depends(get_db)):
    contact = repository_contacts.update_contact(contact_id, updated_contact, db)
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact with id {contact_id} not found")

    return contact

@router.delete("/{contact_id}")
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    contact = repository_contacts.delete_contact(contact_id, db)
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact with id {contact_id} not found")

    return {"message": f"Contact with id {contact_id} deleted"}


