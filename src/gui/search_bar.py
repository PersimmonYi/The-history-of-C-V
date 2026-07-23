"""搜索栏 — 300ms 防抖实时过滤"""

from typing import Callable, Optional
import customtkinter as ctk


class SearchBar(ctk.CTkFrame):
    def __init__(
        self, master,
        on_search: Optional[Callable[[str], None]] = None,
        debounce_ms: int = 300, **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self._on_search = on_search
        self._debounce_ms = debounce_ms
        self._debounce_id: Optional[str] = None

        self.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self._on_input)

        self._entry = ctk.CTkEntry(
            self, placeholder_text="搜索历史...", textvariable=self.search_var,
            height=36, corner_radius=8, border_color="#E0E6ED",
            font=ctk.CTkFont(size=13),
        )
        self._entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._clear_btn = ctk.CTkButton(
            self, text="✕", width=28, height=28,
            fg_color="transparent", hover_color="#F0F0F0",
            text_color="#7F8C8D", command=self.clear,
        )
        self._clear_btn.grid(row=0, column=1, sticky="e")
        self._clear_btn.grid_remove()

    def _on_input(self, *args) -> None:
        text = self.search_var.get()
        if text:
            self._clear_btn.grid()
        else:
            self._clear_btn.grid_remove()

        if self._debounce_id is not None:
            self.after_cancel(self._debounce_id)
        self._debounce_id = self.after(self._debounce_ms, lambda: self._trigger(text))

    def _trigger(self, text: str) -> None:
        if self._on_search:
            self._on_search(text)

    def clear(self) -> None:
        self.search_var.set("")
        self._trigger("")

    def get_text(self) -> str:
        return self.search_var.get()
