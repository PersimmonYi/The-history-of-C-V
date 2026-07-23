"""配置管理 — JSON 文件 + Windows 注册表开机自启"""

import os
import json
import sys
from typing import Any

APP_DIR = os.path.join(os.environ.get("APPDATA", ""), "ClipboardHistory")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")

DEFAULT_CONFIG = {
    "retention_days": 3,
    "auto_start": False,
    "hotkey": "ctrl+shift+v",
    "window_width": 420,
    "window_height": 600,
    "window_x": -1,
    "window_y": -1,
    "window_topmost": True,
}


class Config:
    _instance = None

    def __new__(cls) -> "Config":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._data: dict[str, Any] = {}
        os.makedirs(APP_DIR, exist_ok=True)
        self.load()

    def load(self) -> None:
        try:
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
            else:
                loaded = {}
        except (json.JSONDecodeError, OSError):
            loaded = {}
        self._data = {**DEFAULT_CONFIG, **loaded}

    def save(self) -> None:
        os.makedirs(APP_DIR, exist_ok=True)
        try:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=4, ensure_ascii=False)
        except OSError as e:
            print(f"[Config] 保存失败: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()

    def set_auto_start(self, enabled: bool) -> None:
        import subprocess
        run_key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
        entry_name = "ClipboardHistory"
        exe_path = sys.executable

        if enabled:
            subprocess.run(
                ["reg", "add", run_key, "/v", entry_name, "/t", "REG_SZ", "/d", exe_path, "/f"],
                capture_output=True,
            )
        else:
            subprocess.run(
                ["reg", "delete", run_key, "/v", entry_name, "/f"],
                capture_output=True,
            )
        self.set("auto_start", enabled)

    def is_auto_start_enabled(self) -> bool:
        import subprocess
        result = subprocess.run(
            ["reg", "query", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
             "/v", "ClipboardHistory"],
            capture_output=True,
        )
        return result.returncode == 0

    def reset(self) -> None:
        self._data = {**DEFAULT_CONFIG}
        self.save()
