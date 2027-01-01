
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from google.genai import types


DATABASE_PATH = Path(__file__).resolve().parent / "conversations.db"


@contextmanager
def get_connection():
    """Create and safely close a SQLite database connection."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10,
    )

    try:
        connection.execute("PRAGMA journal_mode=WAL")

        yield connection

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def init_db():
    """Create the conversations table if it does not exist."""

    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                session_id TEXT PRIMARY KEY,
                history_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_history(session_id: str, conversation_history: list):
    """Save or update a conversation's Gemini history."""

    serialized_history = json.dumps(
        [
            content.model_dump(mode="json")
            for content in conversation_history
        ]
    )

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO conversations (session_id, history_json)
            VALUES (?, ?)
            ON CONFLICT(session_id)
            DO UPDATE SET
                history_json = excluded.history_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (session_id, serialized_history),
        )


def load_history(session_id: str) -> list | None:
    """Load and restore a conversation's Gemini history."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT history_json
            FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()

    if row is None:
        return None

    serialized_history = json.loads(row[0])

    return [
        types.Content.model_validate(content)
        for content in serialized_history
    ]


def session_exists(session_id: str) -> bool:
    """Check whether a conversation session exists."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT 1
            FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()

    return row is not None


def delete_session(session_id: str) -> bool:
    """Delete a conversation session."""

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        )

        return cursor.rowcount > 0
