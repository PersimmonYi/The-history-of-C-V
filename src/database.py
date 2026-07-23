"""SQLite 数据库 — 剪贴板历史存储，线程安全"""

import os
import hashlib
import sqlite3
import threading
import time
from typing import Optional
from clipboard_history.config import APP_DIR

DB_PATH = os.path.join(APP_DIR, "history.db")
IMAGES_DIR = os.path.join(APP_DIR, "images")

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS clipboard_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT    NOT NULL,
    content     TEXT,
    preview     TEXT,
    timestamp   REAL    NOT NULL,
    pinned      INTEGER NOT NULL DEFAULT 0,
    source_app  TEXT
);
"""

CREATE_INDEXES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_timestamp ON clipboard_history(timestamp DESC);",
    "CREATE INDEX IF NOT EXISTS idx_pinned ON clipboard_history(pinned);",
    "CREATE INDEX IF NOT EXISTS idx_type ON clipboard_history(type);",
]


class Database:
    def __init__(self, db_path: str = DB_PATH) -> None:
        os.makedirs(APP_DIR, exist_ok=True)
        os.makedirs(IMAGES_DIR, exist_ok=True)
        self._db_path = db_path
        self._lock = threading.Lock()
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        try:
            conn.execute(CREATE_TABLE_SQL)
            for sql in CREATE_INDEXES_SQL:
                conn.execute(sql)
            conn.commit()
        finally:
            conn.close()

    def insert_text(self, content: str, source_app: Optional[str] = None) -> int:
        preview = content[:100].replace("\n", " ").replace("\r", " ")
        timestamp = time.time()
        with self._lock:
            conn = self._get_conn()
            try:
                cursor = conn.execute(
                    """INSERT INTO clipboard_history (type, content, preview, timestamp, source_app)
                       VALUES (?, ?, ?, ?, ?)""",
                    ("text", content, preview, timestamp, source_app),
                )
                conn.commit()
                return cursor.lastrowid
            finally:
                conn.close()

    def insert_image(self, image_bytes: bytes, source_app: Optional[str] = None) -> Optional[int]:
        from PIL import Image
        from io import BytesIO

        timestamp = time.time()
        content_hash = hashlib.sha256(image_bytes).hexdigest()[:8]
        base_name = f"{int(timestamp)}_{content_hash}"
        image_filename = f"{base_name}.png"
        thumb_filename = f"{base_name}_thumb.png"
        image_path = os.path.join(IMAGES_DIR, image_filename)
        thumb_path = os.path.join(IMAGES_DIR, thumb_filename)

        try:
            img = Image.open(BytesIO(image_bytes))
            img.save(image_path, "PNG")
            thumb = img.copy()
            thumb.thumbnail((200, 120), Image.LANCZOS)
            thumb.save(thumb_path, "PNG")
            preview = f"{img.width}×{img.height}|{thumb_filename}"
        except Exception as e:
            print(f"[Database] 图片保存失败: {e}")
            return None

        with self._lock:
            conn = self._get_conn()
            try:
                cursor = conn.execute(
                    """INSERT INTO clipboard_history (type, content, preview, timestamp, source_app)
                       VALUES (?, ?, ?, ?, ?)""",
                    ("image", image_filename, preview, timestamp, source_app),
                )
                conn.commit()
                return cursor.lastrowid
            finally:
                conn.close()

    def get_all(self, search: Optional[str] = None, limit: int = 100, offset: int = 0) -> list[dict]:
        with self._lock:
            conn = self._get_conn()
            try:
                if search and search.strip():
                    keyword = f"%{search.strip()}%"
                    rows = conn.execute(
                        """SELECT * FROM clipboard_history
                           WHERE type = 'text' AND content LIKE ?
                           ORDER BY pinned DESC, timestamp DESC
                           LIMIT ? OFFSET ?""",
                        (keyword, limit, offset),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        """SELECT * FROM clipboard_history
                           ORDER BY pinned DESC, timestamp DESC
                           LIMIT ? OFFSET ?""",
                        (limit, offset),
                    ).fetchall()
                return [dict(row) for row in rows]
            finally:
                conn.close()

    def get_by_id(self, record_id: int) -> Optional[dict]:
        with self._lock:
            conn = self._get_conn()
            try:
                row = conn.execute(
                    "SELECT * FROM clipboard_history WHERE id = ?", (record_id,)
                ).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def get_count(self) -> int:
        with self._lock:
            conn = self._get_conn()
            try:
                row = conn.execute("SELECT COUNT(*) as cnt FROM clipboard_history").fetchone()
                return row["cnt"] if row else 0
            finally:
                conn.close()

    def toggle_pin(self, record_id: int) -> Optional[bool]:
        with self._lock:
            conn = self._get_conn()
            try:
                row = conn.execute(
                    "SELECT pinned FROM clipboard_history WHERE id = ?", (record_id,)
                ).fetchone()
                if row is None:
                    return None
                new_state = 0 if row["pinned"] else 1
                conn.execute(
                    "UPDATE clipboard_history SET pinned = ? WHERE id = ?",
                    (new_state, record_id),
                )
                conn.commit()
                return bool(new_state)
            finally:
                conn.close()

    def _delete_image_files(self, content: str, preview: str) -> None:
        image_path = os.path.join(IMAGES_DIR, content)
        if os.path.exists(image_path):
            os.remove(image_path)
        if preview and "|" in preview:
            thumb_name = preview.split("|")[1]
            thumb_path = os.path.join(IMAGES_DIR, thumb_name)
            if os.path.exists(thumb_path):
                os.remove(thumb_path)

    def delete(self, record_id: int) -> bool:
        with self._lock:
            conn = self._get_conn()
            try:
                row = conn.execute(
                    "SELECT type, content, preview FROM clipboard_history WHERE id = ?",
                    (record_id,),
                ).fetchone()
                if row is None:
                    return False
                if row["type"] == "image":
                    self._delete_image_files(row["content"], row["preview"])
                conn.execute("DELETE FROM clipboard_history WHERE id = ?", (record_id,))
                conn.commit()
                return True
            finally:
                conn.close()

    def clear_all(self) -> int:
        with self._lock:
            conn = self._get_conn()
            try:
                count_row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM clipboard_history"
                ).fetchone()
                total = count_row["cnt"] if count_row else 0
                image_rows = conn.execute(
                    "SELECT content, preview FROM clipboard_history WHERE type = 'image'"
                ).fetchall()
                for row in image_rows:
                    self._delete_image_files(row["content"], row["preview"])
                conn.execute("DELETE FROM clipboard_history")
                conn.commit()
                return total
            finally:
                conn.close()

    def cleanup_expired(self, retention_days: int) -> int:
        cutoff = time.time() - (retention_days * 24 * 60 * 60)
        with self._lock:
            conn = self._get_conn()
            try:
                image_rows = conn.execute(
                    """SELECT content, preview FROM clipboard_history
                       WHERE type = 'image' AND pinned = 0 AND timestamp < ?""",
                    (cutoff,),
                ).fetchall()
                for row in image_rows:
                    self._delete_image_files(row["content"], row["preview"])
                cursor = conn.execute(
                    """DELETE FROM clipboard_history
                       WHERE pinned = 0 AND timestamp < ?""",
                    (cutoff,),
                )
                conn.commit()
                return cursor.rowcount
            finally:
                conn.close()
