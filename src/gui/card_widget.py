"""历史卡片组件 — 文字/图片预览 + 置顶/删除按钮"""

import os
from datetime import datetime
from typing import Callable, Optional

import customtkinter as ctk
from PIL import Image

from clipboard_history.database import IMAGES_DIR

CARD_BG = "#FFFFFF"
CARD_BG_PINNED = "#D6E4F0"
CARD_HOVER = "#F0F5FA"
TEXT_PRIMARY = "#2C3E50"
TEXT_SECONDARY = "#7F8C8D"


class CardWidget(ctk.CTkFrame):
    def __init__(
        self, master, record: dict,
        on_copy: Optional[Callable[[dict], None]] = None,
        on_pin: Optional[Callable[[int], None]] = None,
        on_delete: Optional[Callable[[int], None]] = None,
        **kwargs,
    ) -> None:
        bg = CARD_BG_PINNED if record.get("pinned") else CARD_BG
        super().__init__(master, fg_color=bg, corner_radius=8, height=60, **kwargs)
        self.grid_propagate(False)

        self.record = record
        self.record_id: int = record["id"]
        self.record_type: str = record["type"]
        self.pinned: bool = bool(record["pinned"])
        self._on_copy = on_copy
        self._on_pin = on_pin
        self._on_delete = on_delete

        self._build_ui()
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=0, column=0, sticky="ew", padx=(10, 4), pady=6)
        left.grid_columnconfigure(0, weight=1)

        if self.record_type == "text":
            self._build_text(left)
        else:
            self._build_image(left)

        time_str = self._fmt_time(self.record.get("timestamp", 0))
        ctk.CTkLabel(left, text=time_str, font=ctk.CTkFont(size=10),
                     text_color=TEXT_SECONDARY).grid(row=1, column=0, sticky="w")

        pin_char = "📌" if self.pinned else "📍"
        pin_btn = ctk.CTkButton(
            self, text=pin_char, width=30, height=26,
            fg_color="transparent", hover_color="#D6E4F0",
            text_color=TEXT_PRIMARY if self.pinned else TEXT_SECONDARY,
            font=ctk.CTkFont(size=12), command=self._on_pin_click,
        )
        pin_btn.grid(row=0, column=1, sticky="s", padx=(0, 1), pady=(0, 8))

        del_btn = ctk.CTkButton(
            self, text="✕", width=30, height=26,
            fg_color="transparent", hover_color="#FADBD8",
            text_color=TEXT_SECONDARY, font=ctk.CTkFont(size=12),
            command=self._on_delete_click,
        )
        del_btn.grid(row=0, column=2, sticky="s", padx=(0, 6), pady=(0, 8))

    def _build_text(self, parent: ctk.CTkFrame) -> None:
        content = self.record.get("content", "") or ""
        flat = content.replace("\n", " ").replace("\r", " ").replace("\t", " ")
        while "  " in flat:
            flat = flat.replace("  ", " ")
        preview = flat[:80].strip()
        if len(flat) > 80:
            preview += "…"
        ctk.CTkLabel(parent, text=preview, font=ctk.CTkFont(size=12),
                     text_color=TEXT_PRIMARY, anchor="w").grid(row=0, column=0, sticky="w", pady=(0, 2))

    def _build_image(self, parent: ctk.CTkFrame) -> None:
        preview = self.record.get("preview", "") or ""
        parts = preview.split("|")
        size_info = parts[0] if parts else "图片"
        thumb_name = parts[1] if len(parts) > 1 else ""
        thumb_path = os.path.join(IMAGES_DIR, thumb_name) if thumb_name else ""
        if thumb_path and os.path.exists(thumb_path):
            try:
                img = Image.open(thumb_path)
                w = max(30, int(img.width * 30 / img.height))
                self._thumb_img = ctk.CTkImage(light_image=img, dark_image=img, size=(w, 30))
                ctk.CTkLabel(parent, image=self._thumb_img, text="").grid(row=0, column=0, sticky="w", pady=(0, 2))
                return
            except Exception:
                pass
        ctk.CTkLabel(parent, text=f"🖼 图片 ({size_info})",
                     font=ctk.CTkFont(size=12), text_color=TEXT_PRIMARY).grid(row=0, column=0, sticky="w", pady=(0, 2))

    def _on_click(self, event=None) -> None:
        if self._on_copy:
            self._on_copy(self.record)

    def _on_pin_click(self) -> None:
        if self._on_pin:
            self._on_pin(self.record_id)

    def _on_delete_click(self) -> None:
        if self._on_delete:
            self._on_delete(self.record_id)

    def _on_enter(self, event=None) -> None:
        if not self.pinned:
            self.configure(fg_color=CARD_HOVER)

    def _on_leave(self, event=None) -> None:
        self.configure(fg_color=CARD_BG_PINNED if self.pinned else CARD_BG)

    @staticmethod
    def _fmt_time(timestamp: float) -> str:
        if not timestamp:
            return ""
        now = datetime.now()
        dt = datetime.fromtimestamp(timestamp)
        diff = now - dt
        if diff.days == 0:
            if diff.seconds < 60:
                return "刚刚"
            elif diff.seconds < 3600:
                return f"{diff.seconds // 60}分钟前"
            else:
                return f"{diff.seconds // 3600}小时前"
        elif diff.days == 1:
            return f"昨天 {dt.strftime('%H:%M')}"
        elif diff.days < 7:
            return f"{diff.days}天前 {dt.strftime('%H:%M')}"
        else:
            return dt.strftime("%m-%d %H:%M")
