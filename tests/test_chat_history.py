import tempfile
import unittest
from pathlib import Path

from backend.auth import AuthStore, hash_password
from backend.chat_history import ChatHistoryStore


class ChatHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "auth.sqlite3"
        self.auth_store = AuthStore(database_path)
        self.auth_store.initialize()
        self.history_store = ChatHistoryStore(database_path)
        self.history_store.initialize()
        self.user_one = self.auth_store.create_user(
            "one@example.com",
            password_hash=hash_password("password-one"),
        )
        self.user_two = self.auth_store.create_user(
            "two@example.com",
            password_hash=hash_password("password-two"),
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_chat_sessions_persist_and_are_scoped_to_the_owner(self):
        messages = [
            {"role": "user", "content": "What is in my notes?"},
            {"role": "assistant", "content": "Your notes cover project planning."},
        ]
        self.history_store.save_session(self.user_one["id"], "chat-1", messages)

        restarted_store = ChatHistoryStore(self.history_store.database_path)
        self.assertEqual(len(restarted_store.list_sessions(self.user_one["id"])), 1)
        self.assertEqual(
            restarted_store.get_session(self.user_one["id"], "chat-1")["messages"],
            messages,
        )
        self.assertEqual(restarted_store.list_sessions(self.user_two["id"]), [])
        self.assertIsNone(restarted_store.get_session(self.user_two["id"], "chat-1"))

    def test_saving_session_updates_it_and_delete_is_owner_scoped(self):
        self.history_store.save_session(
            self.user_one["id"],
            "chat-1",
            [{"role": "user", "content": "First question"}],
        )
        self.history_store.save_session(
            self.user_one["id"],
            "chat-1",
            [
                {"role": "user", "content": "Updated question"},
                {"role": "assistant", "content": "Updated answer"},
            ],
        )

        sessions = self.history_store.list_sessions(self.user_one["id"])
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["title"], "Updated question")
        self.assertFalse(self.history_store.delete_session(self.user_two["id"], "chat-1"))
        self.assertTrue(self.history_store.delete_session(self.user_one["id"], "chat-1"))
        self.assertEqual(self.history_store.list_sessions(self.user_one["id"]), [])

    def test_deleting_account_cascades_to_chat_history(self):
        self.history_store.save_session(
            self.user_one["id"],
            "chat-1",
            [{"role": "user", "content": "Private question"}],
        )

        self.assertTrue(self.auth_store.delete_user(self.user_one["id"]))
        self.assertEqual(self.history_store.list_sessions(self.user_one["id"]), [])


if __name__ == "__main__":
    unittest.main()
