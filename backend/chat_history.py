"""Persist chat sessions belonging to authenticated users."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator


class ChatHistoryStore:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    session_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    preview TEXT NOT NULL,
                    messages_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, session_id)
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS chat_sessions_user_updated_idx
                ON chat_sessions(user_id, updated_at DESC)
                """
            )

    def save_session(
        self,
        user_id: str,
        session_id: str,
        messages: list[dict[str, Any]],
    ) -> dict[str, str]:
        first_user_message = next(
            (message for message in messages if message.get("role") == "user"),
            None,
        )
        title = (
            str(first_user_message.get("content", "")).strip()[:50]
            if first_user_message
            else "New Chat"
        ) or "New Chat"
        preview = str(messages[-1].get("content", ""))[:100]
        now = datetime.now(timezone.utc).isoformat()
        messages_json = json.dumps(messages, ensure_ascii=False)

        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO chat_sessions (
                    user_id, session_id, title, preview, messages_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, session_id) DO UPDATE SET
                    title = excluded.title,
                    preview = excluded.preview,
                    messages_json = excluded.messages_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, session_id, title, preview, messages_json, now, now),
            )

        return {
            "id": session_id,
            "title": title,
            "preview": preview,
            "timestamp": now,
        }

    def list_sessions(self, user_id: str) -> list[dict[str, str]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT session_id, title, preview, updated_at
                FROM chat_sessions
                WHERE user_id = ?
                ORDER BY updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [
            {
                "id": row["session_id"],
                "title": row["title"],
                "preview": row["preview"],
                "timestamp": row["updated_at"],
            }
            for row in rows
        ]

    def get_session(self, user_id: str, session_id: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT session_id, title, preview, messages_json, updated_at
                FROM chat_sessions
                WHERE user_id = ? AND session_id = ?
                """,
                (user_id, session_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "id": row["session_id"],
            "title": row["title"],
            "preview": row["preview"],
            "timestamp": row["updated_at"],
            "messages": json.loads(row["messages_json"]),
        }

    def delete_session(self, user_id: str, session_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM chat_sessions WHERE user_id = ? AND session_id = ?",
                (user_id, session_id),
            )
        return cursor.rowcount > 0
