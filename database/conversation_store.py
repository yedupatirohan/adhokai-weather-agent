import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import psycopg
from google.genai import types


DATABASE_PATH = Path(__file__).resolve().parent / "conversations.db"
DEFAULT_DATABASE_PATH = DATABASE_PATH


def using_postgres() -> bool:
    """Use PostgreSQL when configured, except for tests using a temporary SQLite path."""

    return os.getenv("DATABASE_BACKEND", "sqlite").lower() == "postgres" and bool(os.getenv("DATABASE_URL")) and DATABASE_PATH == DEFAULT_DATABASE_PATH


@contextmanager
def get_connection():
    """Create and safely close a PostgreSQL or SQLite connection."""

    if using_postgres():
        connection = psycopg.connect(os.environ["DATABASE_URL"])
    else:
        DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(DATABASE_PATH, timeout=10)

    try:
        if not using_postgres():
            connection.execute("PRAGMA journal_mode=WAL")

        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def execute(connection, query: str, parameters=()):
    """Execute SQL using the placeholder syntax required by each database."""

    if using_postgres():
        query = query.replace("?", "%s")

    return connection.execute(query, parameters)


def extract_first_user_message(conversation_history: list) -> str:
    """Extract the first user message as the conversation title."""

    for content in conversation_history:
        if content.role != "user":
            continue

        for part in content.parts or []:
            message = getattr(part, "text", None)

            if message and message.strip():
                title = " ".join(message.strip().split())

                if len(title) > 60:
                    return title[:57] + "..."

                return title

    return "New conversation"


def init_db():
    """Create tables, migrate existing databases, and backfill titles."""

    with get_connection() as connection:
        execute(
            connection,
            """
            CREATE TABLE IF NOT EXISTS conversations (
                session_id TEXT PRIMARY KEY,
                history_json TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'New conversation',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
        )

        if using_postgres():
            execute(
                connection,
                """
                ALTER TABLE conversations
                ADD COLUMN IF NOT EXISTS title TEXT
                NOT NULL DEFAULT 'New conversation'
                """,
            )
        else:
            columns = {
                row[1]
                for row in execute(
                    connection,
                    "PRAGMA table_info(conversations)",
                ).fetchall()
            }

            if "title" not in columns:
                execute(
                    connection,
                    """
                    ALTER TABLE conversations
                    ADD COLUMN title TEXT NOT NULL
                    DEFAULT 'New conversation'
                    """,
                )

        rows = execute(
            connection,
            """
            SELECT session_id, history_json
            FROM conversations
            WHERE title = 'New conversation'
            """,
        ).fetchall()

        for session_id, history_json in rows:
            try:
                history = [
                    types.Content.model_validate(content)
                    for content in json.loads(history_json)
                ]

                title = extract_first_user_message(history)

                execute(
                    connection,
                    """
                    UPDATE conversations
                    SET title = ?
                    WHERE session_id = ?
                    """,
                    (title, session_id),
                )

            except (ValueError, TypeError, json.JSONDecodeError):
                continue


def save_history(session_id: str, conversation_history: list):
    """Save or update conversation history and its title."""

    serialized_history = json.dumps(
        [
            content.model_dump(mode="json")
            for content in conversation_history
        ]
    )

    title = extract_first_user_message(conversation_history)

    with get_connection() as connection:
        execute(
            connection,
            """
            INSERT INTO conversations (
                session_id,
                history_json,
                title
            )
            VALUES (?, ?, ?)

            ON CONFLICT(session_id)
            DO UPDATE SET
                history_json = excluded.history_json,
                title = CASE
                    WHEN conversations.title = 'New conversation'
                    THEN excluded.title
                    ELSE conversations.title
                END,
                updated_at = CURRENT_TIMESTAMP
            """,
            (session_id, serialized_history, title),
        )


def load_history(session_id: str) -> list | None:
    """Load and restore Gemini conversation history."""

    with get_connection() as connection:
        row = execute(
            connection,
            """
            SELECT history_json
            FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()

    if row is None:
        return None

    return [
        types.Content.model_validate(content)
        for content in json.loads(row[0])
    ]


def list_conversations(limit: int = 20) -> list:
    """Return recent conversations for the sidebar."""

    limit = max(1, min(limit, 100))

    with get_connection() as connection:
        rows = execute(
            connection,
            """
            SELECT session_id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        {
            "session_id": row[0],
            "title": row[1],
            "created_at": row[2],
            "updated_at": row[3],
        }
        for row in rows
    ]


def get_conversation(session_id: str) -> dict | None:
    """Retrieve a conversation with displayable messages."""

    with get_connection() as connection:
        row = execute(
            connection,
            """
            SELECT title, history_json
            FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()

    if row is None:
        return None

    title, serialized_history = row

    history = [
        types.Content.model_validate(content)
        for content in json.loads(serialized_history)
    ]

    messages = []

    for content in history:
        role = "assistant" if content.role == "model" else content.role

        if role not in ("user", "assistant"):
            continue

        text_parts = [
            part.text
            for part in content.parts or []
            if getattr(part, "text", None)
        ]

        message = "\n".join(text_parts).strip()

        if message:
            messages.append({"role": role, "text": message})

    return {
        "session_id": session_id,
        "title": title,
        "messages": messages,
    }


def session_exists(session_id: str) -> bool:
    """Check whether a conversation session exists."""

    with get_connection() as connection:
        row = execute(
            connection,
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
        cursor = execute(
            connection,
            """
            DELETE FROM conversations
            WHERE session_id = ?
            """,
            (session_id,),
        )

        return cursor.rowcount > 0
