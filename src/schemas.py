from pydantic import BaseModel, EmailStr
from datetime import date

class Contact(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    birth_date: date
    additional_info: str | None = None