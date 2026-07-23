"""剪贴板监听 — 后台线程轮询文字和图片"""

import hashlib
import threading
import time
from io import BytesIO
from typing import Callable, Optional

import win32clipboard
from PIL import Image

from clipboard_history.database import Database


class ClipboardMonitor:
    def __init__(
        self,
        db: Database,
        on_new_item: Optional[Callable[[dict], None]] = None,
        poll_interval: float = 0.5,
    ) -> None:
        self._db = db
        self._on_new_item = on_new_item
        self._poll_interval = poll_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_hash: str = ""

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="Clipboard")
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _run_loop(self) -> None:
        while self._running:
            try:
                self._check_clipboard()
            except Exception as e:
                print(f"[Monitor] {e}")
            time.sleep(self._poll_interval)

    def _check_clipboard(self) -> None:
        try:
            win32clipboard.OpenClipboard()
        except Exception:
            return

        try:
            if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_DIB):
                self._handle_image()
            elif win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                self._handle_text()
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

    def _handle_text(self) -> None:
        try:
            content = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
        except Exception:
            return
        if not content or not content.strip():
            return

        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        if content_hash == self._last_hash:
            return
        self._last_hash = content_hash

        record_id = self._db.insert_text(content)
        if record_id:
            self._notify(record_id)

    def _handle_image(self) -> None:
        try:
            dib_data = win32clipboard.GetClipboardData(win32clipboard.CF_DIB)
        except Exception:
            return
        if not dib_data:
            return

        try:
            img = Image.open(BytesIO(dib_data))
            buf = BytesIO()
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
            else:
                img = img.convert("RGB")
            img.save(buf, format="PNG")
            png_bytes = buf.getvalue()
        except Exception:
            png_bytes = dib_data

        content_hash = hashlib.sha256(png_bytes).hexdigest()
        if content_hash == self._last_hash:
            return
        self._last_hash = content_hash

        record_id = self._db.insert_image(png_bytes)
        if record_id:
            self._notify(record_id)

    def _notify(self, record_id: int) -> None:
        if self._on_new_item:
            record = self._db.get_by_id(record_id)
            if record:
                try:
                    self._on_new_item(record)
                except Exception as e:
                    print(f"[Monitor] 回调异常: {e}")
