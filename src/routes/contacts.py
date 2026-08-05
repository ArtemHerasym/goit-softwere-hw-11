from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from starlette import status

from src.database.db import get_db
from src.schemas import Contact as ContactSchema
from src.repository import contacts as repository_contacts
from src.database.models import User
from src.services.auth import auth_service
from src.conf.limiter import limiter
router = APIRouter(
    prefix="/contacts",
    tags=["contacts"],
)

@router.post("/")
@limiter.limit("5/minute")
def create_contact(
    request: Request,
    contact: ContactSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_user),
):
    return repository_contacts.create_contact(contact, db, current_user)

@router.get("/")
def get_contacts(db: Session = Depends(get_db), current_user: User = Depends(auth_service.get_current_user)):
    return repository_contacts.get_contacts(db, current_user)

@router.get("/search")
def search_contact(query: str, db: Session = Depends(get_db), current_user: User = Depends(auth_service.get_current_user)):
    contacts = repository_contacts.search_contacts(query, db, current_user)
    if not contacts:
        return []
    return contacts

@router.get("/birthdays")
def get_upcoming_birthdays(db: Session = Depends(get_db), current_user: User = Depends(auth_service.get_current_user)):
    contacts = repository_contacts.get_upcoming_birthdays(db, current_user)
    if not contacts:
        return []
    return contacts


@router.get("/{contact_id}")
def read_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_user),
):
    contact = repository_contacts.read_contact(contact_id, db, current_user)

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    return contact

@router.put("/{contact_id}")
def update_contact(contact_id: int, updated_contact: ContactSchema, db: Session = Depends(get_db), current_user: User = Depends(auth_service.get_current_user)):
    contact = repository_contacts.update_contact(contact_id, updated_contact, db, current_user)
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Contact with id {contact_id} not found")

    return contact

@router.delete("/{contact_id}")
def delete_contact(contact_id: int, db: Session = Depends(get_db), current_user: User = Depends(auth_service.get_current_user)):
    contact = repository_contacts.delete_contact(contact_id, db, current_user)
    if not contact:
        raise HTTPException(status_code=404, detail=f"Contact with id {contact_id} not found")

    return {"message": f"Contact with id {contact_id} deleted"}


