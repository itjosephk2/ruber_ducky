"""Migrations, run for real on a fresh SQLite file per test.

The session fixture in conftest already runs every upgrade; these tests check the data
moves and the way back down.
"""

import sqlite3
from pathlib import Path

import pytest
from alembic import command
from conftest import alembic_config

BEFORE_MULTI_PERSONA = "5640134fcfb9"  # conversations still had a single persona


@pytest.fixture
def db_file(tmp_path: Path) -> Path:
    return tmp_path / "migrate.db"


def migrate(db_file: Path, revision: str, *, down: bool = False) -> None:
    config = alembic_config(f"sqlite+aiosqlite:///{db_file}")
    (command.downgrade if down else command.upgrade)(config, revision)


def query(db_file: Path, sql: str) -> list[tuple]:
    with sqlite3.connect(db_file) as connection:
        return connection.execute(sql).fetchall()


def test_full_upgrade_and_downgrade(db_file: Path) -> None:
    migrate(db_file, "head")
    migrate(db_file, "base", down=True)
    assert query(db_file, "SELECT name FROM sqlite_master WHERE type = 'table'") == [
        ("alembic_version",)
    ]
    migrate(db_file, "head")


def test_persona_moves_from_conversation_to_its_replies_and_back(db_file: Path) -> None:
    migrate(db_file, BEFORE_MULTI_PERSONA)
    with sqlite3.connect(db_file) as connection:
        connection.executescript(
            """
            INSERT INTO conversations VALUES
                ('c1', 'Pointers', 'study_buddy', '2026-09-26 10:00:00', '2026-09-26 10:00:00');
            INSERT INTO messages VALUES
                ('m1', 'c1', 'user', 'hi', 'complete', '2026-09-26 10:00:01'),
                ('m2', 'c1', 'assistant', 'hey!', 'complete', '2026-09-26 10:00:02');
            """
        )

    migrate(db_file, "head")
    assert query(db_file, "SELECT id, persona, routed_by, model FROM messages ORDER BY id") == [
        ("m1", None, None, None),
        ("m2", "study_buddy", "fallback", None),
    ]
    # The CHECK constraint: an assistant message must name its persona.
    with pytest.raises(sqlite3.IntegrityError):
        query(
            db_file,
            "INSERT INTO messages (id, conversation_id, role, content, status, created_at) "
            "VALUES ('m3', 'c1', 'assistant', 'x', 'complete', '2026-09-26 10:00:03')",
        )

    migrate(db_file, BEFORE_MULTI_PERSONA, down=True)
    assert query(db_file, "SELECT persona FROM conversations") == [("study_buddy",)]


BEFORE_SUBJECTS = "a0fc78d5cb14"  # model per message; chats not yet in subjects


def test_existing_chats_become_loose_chats(db_file: Path) -> None:
    migrate(db_file, BEFORE_SUBJECTS)
    with sqlite3.connect(db_file) as connection:
        connection.execute(
            "INSERT INTO conversations VALUES "
            "('c1', 'Pointers', '2026-09-26 10:00:00', '2026-09-26 10:00:00')"
        )

    migrate(db_file, "head")
    assert query(db_file, "SELECT id, title, subject_id, module_id FROM conversations") == [
        ("c1", "Pointers", None, None)
    ]

    migrate(db_file, BEFORE_SUBJECTS, down=True)
    assert query(db_file, "SELECT id, title FROM conversations") == [("c1", "Pointers")]
