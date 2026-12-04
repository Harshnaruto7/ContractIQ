
import json
import sqlite3
import hashlib

from datetime import datetime, timezone
from pathlib import Path


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "contractiq.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection() -> sqlite3.Connection:
    """
    Create and return a connection to the SQLite database.
    """

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    return conn


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db(default_pointers: dict[str, list[str]]) -> None:
    """
    Create database tables and insert default pointers.
    """

    with get_connection() as conn:

        # Table for predefined and custom pointers
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pointers (
                name TEXT PRIMARY KEY,
                keywords_json TEXT NOT NULL,
                is_custom INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
            """
        )

        # Table for uploaded documents
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_name TEXT NOT NULL,
                content_hash TEXT NOT NULL UNIQUE,
                file_size_mb REAL NOT NULL,
                total_pages INTEGER NOT NULL,
                word_count INTEGER NOT NULL DEFAULT 0,
                character_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # Table for extraction history
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS extraction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_name TEXT NOT NULL,
                file_size_mb REAL NOT NULL,
                total_pages INTEGER NOT NULL,
                selected_pointers_json TEXT NOT NULL,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        now = datetime.now(timezone.utc).isoformat()

        # Insert predefined pointers without duplicating existing ones
        for name, keywords in default_pointers.items():

            conn.execute(
                """
                INSERT OR IGNORE INTO pointers
                (name, keywords_json, is_custom, updated_at)
                VALUES (?, ?, 0, ?)
                """,
                (name, json.dumps(keywords), now),
            )

        conn.commit()


# --------------------------------------------------
# LOAD POINTERS
# --------------------------------------------------

def load_pointers() -> dict[str, list[str]]:
    """
    Load all predefined and custom pointers from SQLite.
    """

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT name, keywords_json
            FROM pointers
            ORDER BY is_custom ASC, name ASC
            """
        ).fetchall()

    return {
        row["name"]: json.loads(row["keywords_json"])
        for row in rows
    }


# --------------------------------------------------
# ADD OR UPDATE CUSTOM POINTERS
# --------------------------------------------------

def upsert_pointer(
    name: str,
    keywords: list[str],
    is_custom: bool = True
) -> None:
    """
    Insert a new pointer or update an existing pointer.
    """

    clean_name = name.strip()

    cleaned_keywords = [
        keyword.strip()
        for keyword in keywords
        if keyword.strip()
    ]

    if not clean_name or not cleaned_keywords:
        return

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO pointers
            (name, keywords_json, is_custom, updated_at)
            VALUES (?, ?, ?, ?)

            ON CONFLICT(name) DO UPDATE SET
                keywords_json = excluded.keywords_json,
                is_custom = excluded.is_custom,
                updated_at = excluded.updated_at
            """,
            (
                clean_name,
                json.dumps(cleaned_keywords),
                int(is_custom),
                now,
            ),
        )

        conn.commit()


# --------------------------------------------------
# SAVE DOCUMENT
# --------------------------------------------------

def save_document(
    document_name: str,
    pdf_bytes: bytes,
    file_size_mb: float,
    total_pages: int,
    word_count: int,
    character_count: int,
) -> int:
    """
    Save document metadata and return its database ID.
    Avoid saving duplicate PDF content.
    """

    content_hash = hashlib.sha256(pdf_bytes).hexdigest()
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO documents (
                document_name,
                content_hash,
                file_size_mb,
                total_pages,
                word_count,
                character_count,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(content_hash) DO UPDATE SET
                updated_at = excluded.updated_at
            """,
            (
                document_name,
                content_hash,
                round(file_size_mb, 2),
                total_pages,
                word_count,
                character_count,
                now,
                now,
            ),
        )

        row = conn.execute(
            """
            SELECT id
            FROM documents
            WHERE content_hash = ?
            """,
            (content_hash,),
        ).fetchone()

        return int(row["id"])


# --------------------------------------------------
# LIST DOCUMENTS
# --------------------------------------------------

def list_documents(limit: int = 50) -> list[dict]:
    """
    Retrieve recently saved documents.
    """

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                id,
                document_name,
                file_size_mb,
                total_pages,
                word_count,
                character_count,
                created_at,
                updated_at
            FROM documents
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# GET ONE DOCUMENT
# --------------------------------------------------

def get_document(document_id: int) -> dict | None:
    """
    Retrieve one document using its database ID.
    """

    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ?
            """,
            (document_id,),
        ).fetchone()

    if row is None:
        return None

    return dict(row)


# --------------------------------------------------
# SAVE EXTRACTION HISTORY
# --------------------------------------------------

def save_extraction_history(
    document_name: str,
    file_size_mb: float,
    total_pages: int,
    selected_pointers: list[str],
    results: list[dict],
) -> int:
    """
    Save an extraction run and return its database ID.
    """

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO extraction_history (
                document_name,
                file_size_mb,
                total_pages,
                selected_pointers_json,
                results_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                document_name,
                round(file_size_mb, 2),
                total_pages,
                json.dumps(selected_pointers),
                json.dumps(results),
                now,
            ),
        )

        conn.commit()

        return int(cursor.lastrowid)


# --------------------------------------------------
# LIST EXTRACTION HISTORY
# --------------------------------------------------

def list_extraction_history(limit: int = 20) -> list[dict]:
    """
    Retrieve recent extraction history without loading full results.
    """

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                id,
                document_name,
                file_size_mb,
                total_pages,
                selected_pointers_json,
                created_at
            FROM extraction_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        {
            "id": row["id"],
            "document_name": row["document_name"],
            "file_size_mb": row["file_size_mb"],
            "total_pages": row["total_pages"],
            "selected_pointers": json.loads(
                row["selected_pointers_json"]
            ),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


# --------------------------------------------------
# GET ONE EXTRACTION HISTORY ENTRY
# --------------------------------------------------

def get_history_entry(history_id: int) -> dict | None:
    """
    Retrieve one extraction history entry with its full results.
    """

    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT *
            FROM extraction_history
            WHERE id = ?
            """,
            (history_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "id": row["id"],
        "document_name": row["document_name"],
        "file_size_mb": row["file_size_mb"],
        "total_pages": row["total_pages"],
        "selected_pointers": json.loads(
            row["selected_pointers_json"]
        ),
        "results": json.loads(row["results_json"]),
        "created_at": row["created_at"],
    }
