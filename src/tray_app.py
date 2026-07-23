"""系统托盘 — pystray 图标 + 右键菜单"""

import threading
from typing import Callable, Optional

from PIL import Image, ImageDraw


def _create_tray_icon(size: int = 32) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = 2
    draw.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=size // 6, fill=(91, 155, 213, 255),
    )
    inner = size // 4
    draw.rounded_rectangle(
        [inner, inner, size - inner, size - inner],
        radius=size // 10, fill=(255, 255, 255, 255),
    )
    line_y1 = size // 2 - 2
    line_y2 = size // 2 + 2
    line_x0 = inner + 4
    line_x1 = size - inner - 4
    draw.rectangle([line_x0, line_y1, line_x1, line_y2], fill=(91, 155, 213, 180))
    return img


class TrayApp:
    def __init__(
        self,
        on_show: Optional[Callable[[], None]] = None,
        on_settings: Optional[Callable[[], None]] = None,
        on_exit: Optional[Callable[[], None]] = None,
    ) -> None:
        self._on_show = on_show
        self._on_settings = on_settings
        self._on_exit = on_exit
        self._tray = None
        self._running = False

    def run(self) -> None:
        import pystray
        icon_img = _create_tray_icon()
        menu = pystray.Menu(
            pystray.MenuItem("显示主窗口", self._handle_show, default=True),
            pystray.MenuItem("设置", self._handle_settings),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._handle_exit),
        )
        self._tray = pystray.Icon("clipboard_history", icon_img, "历史剪贴板", menu)
        self._running = True
        self._tray.run()

    def stop(self) -> None:
        self._running = False
        if self._tray:
            self._tray.stop()

    def _handle_show(self, icon=None, item=None) -> None:
        if self._on_show:
            self._on_show()

    def _handle_settings(self, icon=None, item=None) -> None:
        if self._on_settings:
            self._on_settings()

    def _handle_exit(self, icon=None, item=None) -> None:
        if self._on_exit:
            self._on_exit()

    def run_in_thread(self) -> threading.Thread:
        t = threading.Thread(target=self.run, daemon=True, name="Tray")
        t.start()
        return t
