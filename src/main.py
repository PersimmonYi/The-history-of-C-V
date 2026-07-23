"""历史剪贴板 — 应用入口"""

import os
import sys
import threading

if __package__ is None:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk

from clipboard_history.config import Config
from clipboard_history.database import Database
from clipboard_history.clipboard_monitor import ClipboardMonitor
from clipboard_history.tray_app import TrayApp
from clipboard_history.gui.main_window import MainWindow

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


def _start_hotkey_listener(toggle_callback, hotkey_str: str = "ctrl+shift+v") -> threading.Thread:
    parts = [p.strip().lower() for p in hotkey_str.split("+")]
    modifiers = {p for p in parts if p in ("ctrl", "ctrl_l", "ctrl_r", "alt", "shift", "cmd", "win")}
    keys = [p for p in parts if p not in modifiers]
    pressed_modifiers = set()
    pressed_keys = set()

    def listen():
        from pynput import keyboard

        def on_press(key):
            try:
                k = key.char.lower() if hasattr(key, "char") and key.char else None
            except Exception:
                k = None
            if k:
                pressed_keys.add(k)
            if key in (keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                pressed_modifiers.add("ctrl")
            if key in (keyboard.Key.alt_l, keyboard.Key.alt_r):
                pressed_modifiers.add("alt")
            if key in (keyboard.Key.shift_l, keyboard.Key.shift_r):
                pressed_modifiers.add("shift")
            if modifiers.issubset(pressed_modifiers) and keys:
                trigger = keys[0].lower()
                if trigger in pressed_keys:
                    try:
                        toggle_callback()
                    except Exception:
                        pass

        def on_release(key):
            try:
                k = key.char.lower() if hasattr(key, "char") and key.char else None
            except Exception:
                k = None
            if k and k in pressed_keys:
                pressed_keys.discard(k)
            if key in (keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                pressed_modifiers.discard("ctrl")
            if key in (keyboard.Key.alt_l, keyboard.Key.alt_r):
                pressed_modifiers.discard("alt")
            if key in (keyboard.Key.shift_l, keyboard.Key.shift_r):
                pressed_modifiers.discard("shift")

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        listener.join()

    t = threading.Thread(target=listen, daemon=True, name="Hotkey")
    t.start()
    return t


def main() -> None:
    config = Config()
    print(f"历史剪贴板 启动中... (存储{config.get('retention_days')}天)")

    db = Database()
    deleted = db.cleanup_expired(config.get("retention_days", 3))
    if deleted:
        print(f"已清理 {deleted} 条过期记录")

    app = MainWindow(db=db, config=config)
    monitor = ClipboardMonitor(db=db, on_new_item=app.on_new_clipboard_item, poll_interval=0.5)
    monitor.start()

    def on_show():
        app.after(0, app.show_window)

    def on_settings():
        app.after(0, app._open_settings)

    def on_exit():
        monitor.stop()
        if tray._tray:
            tray.stop()
        db.cleanup_expired(config.get("retention_days", 3))
        config.save()
        app.after(0, app.destroy)
        os._exit(0)

    tray = TrayApp(on_show=on_show, on_settings=on_settings, on_exit=on_exit)
    tray.run_in_thread()

    hotkey = config.get("hotkey", "ctrl+shift+v")
    _start_hotkey_listener(
        toggle_callback=lambda: app.after(0, app.toggle_window),
        hotkey_str=hotkey,
    )
    print(f"全局热键: {hotkey}")

    app.after(500, app.show_window)
    app.mainloop()


if __name__ == "__main__":
    main()
