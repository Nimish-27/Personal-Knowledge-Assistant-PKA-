import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from backend.auth import (
    AuthStore,
    InvalidGoogleCredential,
    UserAlreadyExists,
    hash_password,
    verify_google_credential,
    verify_password,
)
from backend.utils.cache import QueryCache


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = AuthStore(Path(self.temp_dir.name) / "auth.sqlite3")
        self.store.initialize()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_password_hash_verifies_without_storing_plaintext(self):
        password = "correct horse battery staple"
        password_hash = hash_password(password)

        self.assertNotEqual(password_hash, password)
        self.assertTrue(verify_password(password, password_hash))
        self.assertFalse(verify_password("wrong password", password_hash))

    def test_sessions_are_owned_by_their_user_and_expire(self):
        user_one = self.store.create_user(
            "one@example.com",
            password_hash=hash_password("password-one"),
        )
        user_two = self.store.create_user(
            "two@example.com",
            password_hash=hash_password("password-two"),
        )
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        self.store.create_session(user_one["id"], "one-token-hash", expires_at)

        self.assertEqual(self.store.get_user_for_session("one-token-hash"), user_one)
        self.assertIsNone(self.store.get_user_for_session("unknown-token-hash"))

        expired_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.store.create_session(user_two["id"], "expired-token-hash", expired_at)
        self.assertIsNone(self.store.get_user_for_session("expired-token-hash"))

    def test_duplicate_emails_are_case_insensitive(self):
        self.store.create_user(
            "Person@example.com",
            password_hash=hash_password("password-one"),
        )

        with self.assertRaises(UserAlreadyExists):
            self.store.create_user(
                "person@example.com",
                password_hash=hash_password("password-two"),
            )

    def test_list_users_returns_only_user_identity_fields(self):
        user = self.store.create_user(
            "person@example.com",
            password_hash=hash_password("password-one"),
        )

        self.assertEqual(self.store.list_users(), [user])

    def test_account_profile_updates_email_and_name(self):
        user = self.store.create_user(
            "old@example.com",
            password_hash=hash_password("password-one"),
        )

        updated_user = self.store.update_user(
            user["id"],
            "new@example.com",
            "New Name",
        )

        self.assertEqual(
            updated_user,
            {"id": user["id"], "email": "new@example.com", "name": "New Name"},
        )
        self.assertEqual(
            self.store.get_user_by_email("new@example.com")["display_name"],
            "New Name",
        )

    def test_account_deletion_invalidates_sessions_and_removes_user(self):
        user = self.store.create_user(
            "delete@example.com",
            password_hash=hash_password("password-one"),
        )
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        self.store.create_session(user["id"], "delete-token-hash", expires_at)

        self.assertTrue(self.store.delete_user(user["id"]))
        self.assertIsNone(self.store.get_user_for_session("delete-token-hash"))
        self.assertIsNone(self.store.get_user_by_email("delete@example.com"))
        self.assertFalse(self.store.delete_user(user["id"]))

    @patch("backend.auth.id_token.verify_oauth2_token")
    def test_google_sign_in_requires_a_verified_email(self, verify_token):
        verify_token.return_value = {
            "email": "person@example.com",
            "email_verified": True,
            "sub": "google-subject",
        }
        self.assertEqual(
            verify_google_credential("id-token", "client-id"),
            ("person@example.com", "google-subject"),
        )

        verify_token.return_value["email_verified"] = False
        with self.assertRaises(InvalidGoogleCredential):
            verify_google_credential("id-token", "client-id")

    def test_query_cache_keys_are_namespaced_per_user(self):
        first_user_cache = QueryCache(enabled=False, namespace="user-one")
        second_user_cache = QueryCache(enabled=False, namespace="user-two")

        self.assertNotEqual(
            first_user_cache._generate_key("same question"),
            second_user_cache._generate_key("same question"),
        )


if __name__ == "__main__":
    unittest.main()
