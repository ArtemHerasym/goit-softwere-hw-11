import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from main import app
from src.database.db import get_db
from src.database.models import User
from src.services.auth import auth_service
from src.conf.limiter import limiter


client = TestClient(app)


@pytest.fixture
def mock_db():
    return MagicMock(spec=Session)


@pytest.fixture
def current_user():
    return User(
        id=1,
        email="john@example.com",
        confirmed=True,
    )


@pytest.fixture
def contact_payload():
    return {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john@example.com",
        "phone": "+1 555 555 5555",
        "birth_date": "2000-05-10",
        "additional_info": "Test contact",
    }


@pytest.fixture
def override_dependencies(mock_db, current_user):
    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[auth_service.get_current_user] = lambda: current_user

    limiter.enabled = False

    yield

    limiter.enabled = True
    app.dependency_overrides.clear()

def test_create_contact(
    override_dependencies,
    contact_payload,
):
    created_contact = {
        **contact_payload,
        "id": 1,
        "user_id": 1,
    }

    with patch(
        "src.routes.contacts.repository_contacts.create_contact",
        return_value=created_contact,
    ):
        response = client.post(
            "/contacts/",
            json=contact_payload,
        )

    assert response.status_code == 200
    assert response.json()["first_name"] == "John"

def test_get_contacts(
    override_dependencies,
    contact_payload,
):
    contacts = [
        {
            **contact_payload,
            "id": 1,
            "user_id": 1,
        }
    ]

    with patch(
        "src.routes.contacts.repository_contacts.get_contacts",
        return_value=contacts,
    ):
        response = client.get("/contacts/")

    assert response.status_code == 200
    assert response.json() == contacts


def test_search_contacts_found(
    override_dependencies,
    contact_payload,
):
    contacts = [
        {
            **contact_payload,
            "id": 1,
            "user_id": 1,
        }
    ]

    with patch(
        "src.routes.contacts.repository_contacts.search_contacts",
        return_value=contacts,
    ):
        response = client.get(
            "/contacts/search",
            params={"query": "John"},
        )

    assert response.status_code == 200
    assert response.json() == contacts


def test_search_contacts_empty(
    override_dependencies,
):
    with patch(
        "src.routes.contacts.repository_contacts.search_contacts",
        return_value=[],
    ):
        response = client.get(
            "/contacts/search",
            params={"query": "Unknown"},
        )

    assert response.status_code == 200
    assert response.json() == []


def test_get_upcoming_birthdays_empty(
    override_dependencies,
):
    with patch(
        "src.routes.contacts.repository_contacts.get_upcoming_birthdays",
        return_value=[],
    ):
        response = client.get("/contacts/birthdays")

    assert response.status_code == 200
    assert response.json() == []

def test_get_upcoming_birthdays_found(
    override_dependencies,
    contact_payload,
):
    contacts = [
        {
            **contact_payload,
            "id": 1,
            "user_id": 1,
        }
    ]

    with patch(
        "src.routes.contacts.repository_contacts.get_upcoming_birthdays",
        return_value=contacts,
    ):
        response = client.get("/contacts/birthdays")

    assert response.status_code == 200
    assert response.json() == contacts

def test_read_contact_found(
    override_dependencies,
    contact_payload,
):
    contact = {
        **contact_payload,
        "id": 1,
        "user_id": 1,
    }

    with patch(
        "src.routes.contacts.repository_contacts.read_contact",
        return_value=contact,
    ):
        response = client.get("/contacts/1")

    assert response.status_code == 200
    assert response.json() == contact

def test_read_contact_not_found(
    override_dependencies,
):
    with patch(
        "src.routes.contacts.repository_contacts.read_contact",
        return_value=None,
    ):
        response = client.get("/contacts/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Contact not found"

def test_update_contact_success(
    override_dependencies,
    contact_payload,
):
    updated_contact = {
        **contact_payload,
        "first_name": "Mike",
        "id": 1,
        "user_id": 1,
    }

    payload = {
        **contact_payload,
        "first_name": "Mike",
    }

    with patch(
        "src.routes.contacts.repository_contacts.update_contact",
        return_value=updated_contact,
    ):
        response = client.put(
            "/contacts/1",
            json=payload,
        )

    assert response.status_code == 200
    assert response.json()["first_name"] == "Mike"

def test_update_contact_not_found(
    override_dependencies,
    contact_payload,
):
    with patch(
        "src.routes.contacts.repository_contacts.update_contact",
        return_value=None,
    ):
        response = client.put(
            "/contacts/999",
            json=contact_payload,
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Contact with id 999 not found"

def test_delete_contact_success(
    override_dependencies,
    contact_payload,
):
    contact = {
        **contact_payload,
        "id": 1,
        "user_id": 1,
    }

    with patch(
        "src.routes.contacts.repository_contacts.delete_contact",
        return_value=contact,
    ):
        response = client.delete("/contacts/1")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Contact with id 1 deleted"
    }

def test_delete_contact_not_found(
    override_dependencies,
):
    with patch(
        "src.routes.contacts.repository_contacts.delete_contact",
        return_value=None,
    ):
        response = client.delete("/contacts/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Contact with id 999 not found"