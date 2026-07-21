from fastapi import FastAPI

from src.routes import contacts


app = FastAPI(
    title="Contacts API",
    description="REST API for managing contacts",
    version="1.0.0",
)

app.include_router(contacts.router)


@app.get("/")
def root():
    return {"message": "Contacts API is running"}