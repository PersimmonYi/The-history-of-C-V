"""主窗口 — 搜索 + 卡片列表 + 全局热键"""

import os
from io import BytesIO

import customtkinter as ctk
import win32clipboard
from PIL import Image

from clipboard_history.config import Config
from clipboard_history.database import Database, IMAGES_DIR
from .card_widget import CardWidget
from .search_bar import SearchBar
from .settings_dialog import SettingsDialog

BG = "#F5F7FA"
PRIMARY = "#5B9BD5"
TEXT_PRIMARY = "#2C3E50"
TEXT_SECONDARY = "#7F8C8D"


class MainWindow(ctk.CTk):
    def __init__(self, db: Database, config: Config, **kwargs) -> None:
        super().__init__(**kwargs)
        self._db = db
        self._config = config
        self._search_text = ""
        self._card_widgets: list[CardWidget] = []
        self._setup_window()
        self._build_ui()
        self._load_records()

    def _setup_window(self) -> None:
        self.title("历史剪贴板")
        w = self._config.get("window_width", 420)
        h = self._config.get("window_height", 600)
        self.geometry(f"{w}x{h}")
        self.minsize(320, 400)

        x = self._config.get("window_x", -1)
        y = self._config.get("window_y", -1)
        if x < 0 or y < 0:
            self.update_idletasks()
            x = self.winfo_screenwidth() - w - 20
            y = self.winfo_screenheight() - h - 60
        self.geometry(f"+{x}+{y}")

        self._topmost = self._config.get("window_topmost", True)
        self.attributes("-topmost", self._topmost)
        self.configure(fg_color=BG)
        self.protocol("WM_DELETE_WINDOW", self.hide_window)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top_bar = ctk.CTkFrame(self, fg_color="transparent", height=44)
        top_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        top_bar.grid_columnconfigure(0, weight=1)

        self._search_bar = SearchBar(top_bar, on_search=self._on_search, height=36)
        self._search_bar.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._topmost_btn = ctk.CTkButton(
            top_bar, text="", width=36, height=36,
            fg_color="transparent", hover_color="#D6E4F0",
            text_color=PRIMARY if self._topmost else TEXT_SECONDARY,
            font=ctk.CTkFont(size=14), command=self._toggle_topmost,
        )
        self._topmost_btn.grid(row=0, column=1, sticky="e", padx=(0, 4))
        self._update_topmost_btn()

        self._settings_btn = ctk.CTkButton(
            top_bar, text="⚙", width=36, height=36,
            fg_color="transparent", hover_color="#D6E4F0",
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=16),
            command=self._open_settings,
        )
        self._settings_btn.grid(row=0, column=2, sticky="e")

        self._scroll_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=PRIMARY,
            scrollbar_button_hover_color="#3A7CC3",
        )
        self._scroll_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self._scroll_frame.grid_columnconfigure(0, weight=1)

        self._status_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=10), text_color=TEXT_SECONDARY,
        )
        self._status_label.grid(row=2, column=0, sticky="e", padx=16, pady=(0, 6))

        self._empty_label = ctk.CTkLabel(
            self._scroll_frame, text="📋\n暂无历史记录\n开始复制内容吧",
            font=ctk.CTkFont(size=14), text_color=TEXT_SECONDARY,
        )

    def _load_records(self) -> None:
        records = self._db.get_all(search=self._search_text, limit=200)
        self._render_cards(records)

    def _render_cards(self, records: list[dict]) -> None:
        for w in self._card_widgets:
            w.destroy()
        self._card_widgets.clear()

        if not records:
            self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self._empty_label.place_forget()

        for i, record in enumerate(records):
            card = CardWidget(
                self._scroll_frame, record,
                on_copy=self._on_card_copy,
                on_pin=self._on_card_pin,
                on_delete=self._on_card_delete,
            )
            card.grid(row=i, column=0, sticky="ew", pady=(0, 6), padx=4)
            self._card_widgets.append(card)

        total = self._db.get_count()
        shown = len(records)
        if self._search_text:
            self._status_label.configure(text=f"显示 {shown} / {total} 条")
        else:
            self._status_label.configure(text=f"共 {total} 条")

    def _on_search(self, text: str) -> None:
        self._search_text = text
        self._load_records()

    def _on_card_copy(self, record: dict) -> None:
        try:
            if record["type"] == "text":
                self._copy_text(record["content"])
            elif record["type"] == "image":
                self._copy_image(record["content"])
            else:
                return
        except Exception as e:
            print(f"[Window] 复制失败: {e}")
            return
        self._show_copied()
        self.after(400, self.hide_window)

    def _on_card_pin(self, record_id: int) -> None:
        self._db.toggle_pin(record_id)
        self._load_records()

    def _on_card_delete(self, record_id: int) -> None:
        self._db.delete(record_id)
        self._load_records()

    def _copy_text(self, content: str) -> None:
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(content, win32clipboard.CF_UNICODETEXT)
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

    def _copy_image(self, filename: str) -> None:
        path = os.path.join(IMAGES_DIR, filename)
        if not os.path.exists(path):
            return
        img = Image.open(path)
        buf = BytesIO()
        img.convert("RGB").save(buf, format="BMP")
        bmp_data = buf.getvalue()[14:]
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, bmp_data)
        finally:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass

    def show_window(self) -> None:
        self._load_records()
        self.deiconify()
        self.lift()
        self.focus_force()

    def hide_window(self) -> None:
        try:
            self._config.set("window_x", self.winfo_x())
            self._config.set("window_y", self.winfo_y())
            self._config.set("window_width", self.winfo_width())
            self._config.set("window_height", self.winfo_height())
        except Exception:
            pass
        self.withdraw()

    def toggle_window(self) -> None:
        if self.state() == "withdrawn" or self.state() == "iconic":
            self.show_window()
        else:
            self.hide_window()

    def _toggle_topmost(self) -> None:
        self._topmost = not self._topmost
        self.attributes("-topmost", self._topmost)
        self._config.set("window_topmost", self._topmost)
        self._update_topmost_btn()

    def _update_topmost_btn(self) -> None:
        if self._topmost:
            self._topmost_btn.configure(text="📌", text_color=PRIMARY)
        else:
            self._topmost_btn.configure(text="📍", text_color=TEXT_SECONDARY)

    def _show_copied(self) -> None:
        orig = self.title()
        self.title("✓ 已复制")
        self.after(600, lambda: self.title(orig))

    def _open_settings(self) -> None:
        SettingsDialog(
            self, config=self._config,
            on_clear_all=lambda: (self._db.clear_all(), self._load_records()),
            on_config_changed=self._load_records,
        )

    def on_new_clipboard_item(self, record: dict) -> None:
        if self._search_text:
            return
        self.after(100, self._load_records)

    def destroy(self) -> None:
        try:
            self._config.save()
        except Exception:
            pass
        super().destroy()
