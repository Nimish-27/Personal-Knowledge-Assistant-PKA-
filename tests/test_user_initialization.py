import asyncio
import threading
import unittest
from unittest.mock import Mock, patch

from fastapi import BackgroundTasks, Response

from backend.main import (
    LoginRequest,
    app,
    assistant_initialization_errors,
    assistant_initializing,
    initialize_user_assistant,
    login,
    lifespan,
)


class UserAssistantInitializationTests(unittest.TestCase):
    def setUp(self):
        self.user = {"id": "test-user", "email": "user@example.com", "name": "User"}
        assistant_initialization_errors.pop(self.user["id"], None)
        assistant_initializing.discard(self.user["id"])

    def tearDown(self):
        assistant_initialization_errors.pop(self.user["id"], None)
        assistant_initializing.discard(self.user["id"])

    def test_initialization_is_idempotent_for_a_user(self):
        assistant = Mock()
        assistant.is_initialized = False

        def initialize(*, force_rebuild):
            assistant.is_initialized = True
            return True

        assistant.initialize.side_effect = initialize
        with patch("backend.main.get_assistant", return_value=assistant):
            self.assertTrue(initialize_user_assistant(self.user))
            self.assertTrue(initialize_user_assistant(self.user))

        assistant.initialize.assert_called_once_with(force_rebuild=False)
        self.assertNotIn(self.user["id"], assistant_initialization_errors)

    def test_failed_initialization_is_recorded_and_can_be_retried(self):
        assistant = Mock()
        assistant.is_initialized = False
        assistant.initialize.side_effect = RuntimeError("vector store unavailable")
        with patch("backend.main.get_assistant", return_value=assistant):
            self.assertFalse(initialize_user_assistant(self.user))
            self.assertIn(self.user["id"], assistant_initialization_errors)
            self.assertNotIn(self.user["id"], assistant_initializing)

            def initialize(*, force_rebuild):
                assistant.is_initialized = True
                return True

            assistant.initialize.side_effect = initialize
            self.assertTrue(initialize_user_assistant(self.user))

        self.assertNotIn(self.user["id"], assistant_initialization_errors)

    def test_application_startup_initializes_every_existing_user(self):
        users = [
            {"id": "user-one", "email": "one@example.com", "name": "One"},
            {"id": "user-two", "email": "two@example.com", "name": "Two"},
        ]
        initialization_started = threading.Event()
        release_initialization = threading.Event()
        all_users_initialized = threading.Event()
        initialized_users = []

        def initialize(user):
            if user == users[0]:
                initialization_started.set()
                release_initialization.wait(timeout=2)
            initialized_users.append(user)
            if len(initialized_users) == len(users):
                all_users_initialized.set()

        async def run_lifespan():
            async with lifespan(app):
                self.assertTrue(await asyncio.to_thread(initialization_started.wait, 1))
                release_initialization.set()
                self.assertTrue(await asyncio.to_thread(all_users_initialized.wait, 1))
                await asyncio.sleep(0.05)

        with (
            patch("backend.main.settings.ensure_directories"),
            patch("backend.main.auth_store.initialize"),
            patch("backend.main.chat_history_store.initialize"),
            patch("backend.main.auth_store.list_users", return_value=users),
            patch("backend.main.initialize_user_assistant", side_effect=initialize),
        ):
            asyncio.run(run_lifespan())

        self.assertEqual(initialized_users, users)

    def test_successful_login_initializes_the_authenticated_user(self):
        account = {
            "id": self.user["id"],
            "email": self.user["email"],
            "display_name": self.user["name"],
            "password_hash": "hashed-password",
        }
        with (
            patch("backend.main.auth_store.get_user_by_email", return_value=account),
            patch("backend.main.verify_password", return_value=True),
            patch("backend.main.auth_store.create_session"),
            patch("backend.main.initialize_user_assistant", return_value=True) as initialize,
        ):
            background_tasks = BackgroundTasks()
            result = asyncio.run(
                login(
                    LoginRequest(email=self.user["email"], password="password"),
                    Response(),
                    background_tasks,
                )
            )

        self.assertEqual(result["user"], self.user)
        self.assertEqual(len(background_tasks.tasks), 1)
        self.assertIs(background_tasks.tasks[0].func, initialize)
        self.assertEqual(background_tasks.tasks[0].args, (self.user,))


if __name__ == "__main__":
    unittest.main()
