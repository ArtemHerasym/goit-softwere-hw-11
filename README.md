# Contacts API

A REST API for managing contacts, built with FastAPI, SQLAlchemy, PostgreSQL, and Pydantic.

## Features

- Create a contact
- Get all contacts
- Get a contact by ID
- Update a contact
- Delete a contact
- Search contacts by first name, last name, or email
- Find contacts with birthdays in the next 7 days
- Automatic Swagger documentation
- Pydantic data validation
- PostgreSQL database integration
- Alembic database migrations

## Technologies

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- Alembic
- Poetry
- Docker

## Project Structure

```text
.
├── main.py
├── alembic.ini
├── migrations/
├── src/
│   ├── database/
│   │   ├── db.py
│   │   └── models.py
│   ├── repository/
│   │   └── contacts.py
│   ├── routes/
│   │   └── contacts.py
│   └── schemas.py
├── pyproject.toml
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ArtemHerasym/goit-softwere-hw-11.git
cd goit-softwere-hw-11
```

### 2. Install dependencies

```bash
poetry install
```

### 3. Start PostgreSQL with Docker

Replace `your_password` with your own PostgreSQL password.

```bash
docker run --name contacts-postgres `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=your_password `
  -e POSTGRES_DB=contacts_db `
  -p 5432:5432 `
  -d postgres
```

If the container already exists:

```bash
docker start contacts-postgres
```

### 4. Configure the database connection

Create a `.env` file in the project root:

```env
DATABASE_URL=DATABASE_URL=postgresql+psycopg2://postgres:your_password@localhost:5432/contacts_db
```

Make sure `.env` is included in `.gitignore`.

### 5. Apply database migrations

```bash
poetry run alembic upgrade head
```

### 6. Run the application

```bash
poetry run uvicorn main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/contacts/` | Create a new contact |
| GET | `/contacts/` | Get all contacts |
| GET | `/contacts/search?query=value` | Search contacts |
| GET | `/contacts/birthdays` | Get upcoming birthdays |
| GET | `/contacts/{contact_id}` | Get a contact by ID |
| PUT | `/contacts/{contact_id}` | Update a contact |
| DELETE | `/contacts/{contact_id}` | Delete a contact |

## Contact Fields

A contact contains:

- `first_name`
- `last_name`
- `email`
- `phone`
- `birth_date`
- `additional_info` — optional

Example request body:

```json
{
  "first_name": "John",
  "last_name": "Smith",
  "email": "john.smith@example.com",
  "phone": "+1234567890",
  "birth_date": "2000-07-25",
  "additional_info": "Example contact"
}
```
