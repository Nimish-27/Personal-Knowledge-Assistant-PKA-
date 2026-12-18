"""Local account storage and Google OpenID credential verification."""

import base64
import hashlib
import hmac
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from google.auth.exceptions import TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_LENGTH = 64


class UserAlreadyExists(Exception):
    """Raised when an email or Google subject is already registered."""


class InvalidGoogleCredential(Exception):
    """Raised when Google does not accept or verify an ID token."""


class GoogleProviderUnavailable(Exception):
    """Raised when Google's token verification service cannot be reached."""


def normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if len(normalized) > 254 or not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Enter a valid email address.")
    return normalized


def normalize_display_name(name: str, email: str | None = None) -> str:
    normalized = name.strip()
    if not normalized and email:
        normalized = re.sub(r"[._-]+", " ", email.split("@", 1)[0]).title()
    if not normalized or len(normalized) > 80:
        raise ValueError("Name must contain between 1 and 80 characters.")
    return normalized


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_LENGTH,
    )
    salt_text = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_text = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt_text}${digest_text}"


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False

    try:
        algorithm, n, r, p, salt_text, expected_text = password_hash.split("$")
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(expected_text.encode("ascii"))
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
    except (ValueError, TypeError, UnicodeEncodeError):
        return False

    return hmac.compare_digest(actual, expected)


class AuthStore:
    """Persist users and hashed opaque session tokens in SQLite."""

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

    @staticmethod
    def _user_from_row(row: sqlite3.Row | None) -> dict[str, str] | None:
        if row is None:
            return None
        return {
            "id": row["id"],
            "email": row["email"],
            "name": row["display_name"],
        }

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    display_name TEXT NOT NULL DEFAULT '',
                    password_hash TEXT,
                    google_subject TEXT UNIQUE,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS sessions_user_id_idx
                    ON sessions(user_id);
                """
            )
            user_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(users)")
            }
            if "display_name" not in user_columns:
                connection.execute(
                    "ALTER TABLE users ADD COLUMN display_name TEXT NOT NULL DEFAULT ''"
                )
            for row in connection.execute(
                "SELECT id, email FROM users WHERE display_name = ''"
            ).fetchall():
                connection.execute(
                    "UPDATE users SET display_name = ? WHERE id = ?",
                    (normalize_display_name("", row["email"]), row["id"]),
                )
            now = datetime.now(timezone.utc).isoformat()
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))

    def create_user(
        self,
        email: str,
        password_hash: str | None = None,
        google_subject: str | None = None,
        display_name: str | None = None,
    ) -> dict[str, str]:
        normalized_email = normalize_email(email)
        normalized_name = normalize_display_name(display_name or "", normalized_email)
        user_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self._connection() as connection:
                connection.execute(
                    """
                    INSERT INTO users (
                        id, email, display_name, password_hash, google_subject, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        normalized_email,
                        normalized_name,
                        password_hash,
                        google_subject,
                        now,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise UserAlreadyExists from error
        return {"id": user_id, "email": normalized_email, "name": normalized_name}

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT id, email, display_name, password_hash, google_subject
                FROM users WHERE email = ? COLLATE NOCASE
                """,
                (normalize_email(email),),
            ).fetchone()
        if row is None:
            return None
        return dict(row)

    def list_users(self) -> list[dict[str, str]]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT id, email, display_name
                FROM users
                ORDER BY created_at, id
                """
            ).fetchall()
        return [
            {"id": row["id"], "email": row["email"], "name": row["display_name"]}
            for row in rows
        ]

    def get_user_by_google_subject(self, subject: str) -> dict[str, str] | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT id, email, display_name FROM users WHERE google_subject = ?",
                (subject,),
            ).fetchone()
        return self._user_from_row(row)

    def get_user_for_session(self, token_hash: str) -> dict[str, str] | None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT users.id, users.email, users.display_name
                FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ? AND sessions.expires_at > ?
                """,
                (token_hash, now),
            ).fetchone()
        return self._user_from_row(row)

    def update_user(self, user_id: str, email: str, display_name: str) -> dict[str, str] | None:
        normalized_email = normalize_email(email)
        normalized_name = normalize_display_name(display_name)
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    """
                    UPDATE users
                    SET email = ?, display_name = ?
                    WHERE id = ?
                    """,
                    (normalized_email, normalized_name, user_id),
                )
                if cursor.rowcount == 0:
                    return None
        except sqlite3.IntegrityError as error:
            raise UserAlreadyExists from error
        return {"id": user_id, "email": normalized_email, "name": normalized_name}

    def delete_user(self, user_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return cursor.rowcount > 0

    def create_session(self, user_id: str, token_hash: str, expires_at: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO sessions (token_hash, user_id, expires_at, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (token_hash, user_id, expires_at, now),
            )

    def delete_session(self, token_hash: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash,),
            )


def verify_google_credential(credential: str, client_id: str) -> tuple[str, str]:
    if not client_id:
        raise GoogleProviderUnavailable("Google sign-in is not configured.")

    try:
        claims = id_token.verify_oauth2_token(credential, Request(), client_id)
    except ValueError as error:
        raise InvalidGoogleCredential from error
    except TransportError as error:
        raise GoogleProviderUnavailable from error

    email = claims.get("email", "")
    subject = claims.get("sub", "")
    if not isinstance(email, str) or not isinstance(subject, str):
        raise InvalidGoogleCredential
    try:
        normalized_email = normalize_email(email)
    except (TypeError, ValueError) as error:
        raise InvalidGoogleCredential from error

    if (
        str(claims.get("email_verified", "")).lower() != "true"
        or not subject
    ):
        raise InvalidGoogleCredential

    return normalized_email, subject
