from fastapi import FastAPI

from src.routes import contacts
from src.routes import auth


app = FastAPI(
    title="Contacts API",
    description="REST API for managing contacts",
    version="1.0.0",
)

app.include_router(contacts.router)
app.include_router(auth.router, prefix="/api")


@app.get("/")
def root():
    return {"message": "Contacts API is running"}