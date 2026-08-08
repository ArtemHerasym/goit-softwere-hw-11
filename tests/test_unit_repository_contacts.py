from datetime import date, timedelta
import unittest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from sqlalchemy.sql.functions import current_user

from src.database.models import Contact, User
from src.repository.contacts import (
    get_contacts,
    create_contact,
    read_contact,
    update_contact,
    delete_contact,
    search_contacts,
    birthday_in_day,
    get_upcoming_birthdays,
)
from src.schemas import Contact as ContactSchema


class TestContacts(unittest.TestCase):

    def setUp(self):
        self.session = MagicMock(spec=Session)
        self.user = User(id=1)

    def test_get_contacts(self):
        contacts = [Contact(), Contact()]
        self.session.query().filter().all.return_value = contacts
        result = get_contacts(self.session, self.user)
        self.assertEqual(result, contacts)

    def test_create_contact(self):
        contact_data = MagicMock(spec=ContactSchema)

        contact_data.model_dump.return_value = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@doe",
            "phone": "+1 555 555 555",
            "birth_date": "1970-01-01",
            "additional_info": "Additional info",

        }

        result = create_contact(
            contact_data,
            self.session,
            self.user,
        )

        self.assertEqual(result.user_id, self.user.id)

        self.session.add.assert_called_once_with(result)
        self.session.commit.assert_called_once()
        self.session.refresh.assert_called_once_with(result)

    def test_read_contact_found(self):
        contact = Contact(id=1, user_id=self.user.id)

        self.session.query().filter().first.return_value = contact

        result = read_contact(
            contact.id,
            self.session,
            self.user,
        )

        self.assertEqual(result, contact)

    def test_read_contact_not_found(self):
        self.session.query().filter().first.return_value = None
        result = read_contact(
            999,
            self.session,
            self.user,
        )

        self.assertIsNone(result)

    def test_update_contact_success(self):
        existing_contact = Contact(
            id=1,
            user_id=self.user.id,
            first_name="John",
        )

        updated_data = MagicMock(spec=ContactSchema)
        updated_data.model_dump.return_value = {
            "first_name": "Mike"
        }

        with patch(
                "src.repository.contacts.read_contact",
                return_value=existing_contact,
        ):
            result = update_contact(
                existing_contact.id,
                updated_data,
                self.session,
                self.user,
            )

        self.assertEqual(result.first_name, "Mike")
        self.session.commit.assert_called_once()
        self.session.refresh.assert_called_once_with(result)

    def test_update_contact_not_found(self):
        updated_data = MagicMock(spec=ContactSchema)

        with patch(
                "src.repository.contacts.read_contact",
                return_value=None,
        ):
            result = update_contact(
                999,
                updated_data,
                self.session,
                self.user,
            )

        self.assertIsNone(result)
        self.session.commit.assert_not_called()
        self.session.refresh.assert_not_called()

    def test_delete_contact_success(self):
        contact = Contact(
            id=1,
            user_id=self.user.id,
        )

        with patch(
                "src.repository.contacts.read_contact",
                return_value=contact,
        ):
            result = delete_contact(
                contact.id,
                self.session,
                self.user,
            )

        self.assertEqual(result, contact)
        self.session.delete.assert_called_once_with(result)
        self.session.commit.assert_called_once()

    def test_delete_contact_not_found(self):
        with patch(
                "src.repository.contacts.read_contact",
                return_value=None,
        ):
            result = delete_contact(
                999,
                self.session,
                self.user,
            )

        self.assertIsNone(result)
        self.session.delete.assert_not_called()
        self.session.commit.assert_not_called()

    def test_search_contacts(self):
        contacts = [
            Contact(id=1, user_id=self.user.id, first_name="John"),
        ]

        self.session.query().filter().all.return_value = contacts

        result = search_contacts(
            "John",
            self.session,
            self.user,
        )

        self.assertEqual(result, contacts)

    def test_search_contacts_not_found(self):
        self.session.query().filter().all.return_value = []

        result = search_contacts(
            "Unknown",
            self.session,
            self.user,
        )

        self.assertEqual(result, [])

    def test_birthday_in_day_normal(self):
        birth_date = date(2000, 5, 10)

        result = birthday_in_day(
            birth_date,
            2026,
        )

        self.assertEqual(result, date(2026, 5, 10))

    def test_birthday_in_day_leap_year_fallback(self):
        birth_date = date(2000, 2, 29)

        result = birthday_in_day(
            birth_date,
            2026,
        )

        self.assertEqual(result, date(2026, 3, 1))

    def test_get_upcoming_birthdays(self):
        contact = Contact(
            id=1,
            user_id=self.user.id,
            birth_date=date(2000, 1, 1),
        )

        self.session.query().filter().all.return_value = [contact]

        with patch(
                "src.repository.contacts.birthday_in_day",
                return_value=date.today(),
        ):
            result = get_upcoming_birthdays(
                self.session,
                self.user,
            )

        self.assertEqual(result, [contact])

    def test_get_upcoming_birthdays_outside_range(self):
        contact = Contact(
            id=1,
            user_id=self.user.id,
            birth_date=date(2000, 1, 1),
        )

        self.session.query().filter().all.return_value = [contact]

        with patch(
                "src.repository.contacts.birthday_in_day",
                return_value=date.today() + timedelta(days=8),
        ):
            result = get_upcoming_birthdays(
                self.session,
                self.user,
            )

        self.assertEqual(result, [])

    def test_get_upcoming_birthdays_birthday_already_passed(self):
        contact = Contact(
            id=1,
            user_id=self.user.id,
            birth_date=date(2000, 1, 1),
        )

        self.session.query().filter().all.return_value = [contact]

        today = date.today()

        with patch(
                "src.repository.contacts.birthday_in_day",
                side_effect=[
                    today - timedelta(days=1),
                    today + timedelta(days=1),
                ],
        ):
            result = get_upcoming_birthdays(
                self.session,
                self.user,
            )

        self.assertEqual(result, [contact])