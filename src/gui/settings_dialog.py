"""设置对话框 — 存储时长 / 开机自启 / 清空历史"""

from typing import Callable, Optional
import customtkinter as ctk
from clipboard_history.config import Config


class SettingsDialog(ctk.CTkToplevel):
    RETENTION_OPTIONS = ["1天", "3天", "5天"]

    def __init__(
        self, master, config: Config,
        on_clear_all: Optional[Callable[[], None]] = None,
        on_config_changed: Optional[Callable[[], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(master, **kwargs)
        self._config = config
        self._on_clear_all = on_clear_all
        self._on_config_changed = on_config_changed

        self.title("设置")
        self.geometry("360x320")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - 360) // 2
        y = master.winfo_y() + (master.winfo_height() - 320) // 2
        self.geometry(f"+{x}+{y}")

        self._build_ui()

    def _build_ui(self) -> None:
        ctk.CTkLabel(self, text="设置", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#2C3E50").pack(pady=(20, 16))

        ctk.CTkLabel(self, text="历史记录存储时长", font=ctk.CTkFont(size=13),
                     text_color="#2C3E50").pack(anchor="w", padx=30, pady=(0, 4))

        self._retention_var = ctk.StringVar(value=f"{self._config.get('retention_days', 3)}天")
        ctk.CTkOptionMenu(
            self, values=self.RETENTION_OPTIONS, variable=self._retention_var,
            command=self._on_retention, width=300, height=34,
            fg_color="#5B9BD5", button_color="#3A7CC3", button_hover_color="#2E6DA4",
            dropdown_fg_color="#FFFFFF", dropdown_text_color="#2C3E50",
            dropdown_hover_color="#D6E4F0",
        ).pack(padx=30, pady=(0, 16))

        self._auto_start_var = ctk.BooleanVar(value=self._config.get("auto_start", False))
        ctk.CTkCheckBox(
            self, text="开机自动启动", variable=self._auto_start_var,
            command=self._on_auto_start, fg_color="#5B9BD5", hover_color="#3A7CC3",
            text_color="#2C3E50", font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=30, pady=(0, 16))

        hotkey = self._config.get("hotkey", "ctrl+shift+v")
        ctk.CTkLabel(self, text=f"全局热键: {hotkey}",
                     font=ctk.CTkFont(size=12), text_color="#7F8C8D").pack(anchor="w", padx=30, pady=(0, 20))

        ctk.CTkFrame(self, height=1, fg_color="#E0E6ED").pack(fill="x", padx=30, pady=(0, 16))

        ctk.CTkButton(
            self, text="清空所有历史记录", command=self._on_clear,
            width=200, height=34, fg_color="transparent", hover_color="#FADBD8",
            text_color="#E74C3C", border_color="#E74C3C", border_width=1,
            font=ctk.CTkFont(size=13),
        ).pack(pady=(0, 16))

    def _on_retention(self, value: str) -> None:
        days = int(value.replace("天", ""))
        self._config.set("retention_days", days)
        if self._on_config_changed:
            self._on_config_changed()

    def _on_auto_start(self) -> None:
        try:
            self._config.set_auto_start(self._auto_start_var.get())
        except Exception as e:
            print(f"[Settings] 开机自启设置失败: {e}")

    def _on_clear(self) -> None:
        confirm = ctk.CTkToplevel(self)
        confirm.title("确认")
        confirm.geometry("300x130")
        confirm.transient(self)
        confirm.grab_set()
        confirm.resizable(False, False)
        confirm.update_idletasks()
        cx = self.winfo_x() + (self.winfo_width() - 300) // 2
        cy = self.winfo_y() + (self.winfo_height() - 130) // 2
        confirm.geometry(f"+{cx}+{cy}")

        ctk.CTkLabel(confirm, text="确定要清空所有历史记录吗？\n此操作不可恢复。",
                     font=ctk.CTkFont(size=13), text_color="#2C3E50").pack(pady=(20, 12))

        btn_frame = ctk.CTkFrame(confirm, fg_color="transparent")
        btn_frame.pack()

        ctk.CTkButton(btn_frame, text="取消", width=80, height=30,
                      fg_color="transparent", hover_color="#F0F0F0",
                      text_color="#2C3E50", border_color="#E0E6ED", border_width=1,
                      command=confirm.destroy).pack(side="left", padx=(0, 10))

        def do_clear():
            if self._on_clear_all:
                self._on_clear_all()
            confirm.destroy()

        ctk.CTkButton(btn_frame, text="确定清空", width=80, height=30,
                      fg_color="#E74C3C", hover_color="#C0392B",
                      text_color="#FFFFFF", command=do_clear).pack(side="left")
