from sqlalchemy import String, Date, Column, Integer
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

class Contact(Base):
    __tablename__ = 'contact'
    id = Column(Integer, primary_key=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), nullable=False)
    phone = Column(String(30), nullable=False)
    birth_date = Column(Date, nullable=False)
    additional_info = Column(String(250), nullable=True)