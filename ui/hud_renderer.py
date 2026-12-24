import json
from queue import SimpleQueue

import pyglet

from ui.layout import Slot


class HUDRenderer:
    """
    Создаёт HUDWindow и регистрирует панели согласно конфигу.

    config/hud.json:
    {
        "width": 1100,
        "height": 580,
        "panels": ["arena"]
    }

    Доступные панели:
      "arena"  → ArenaPanel в CENTER  (юниты обеих команд + таймер)
      "log"    → LogPanel   в LEFT    (скрыт по умолчанию, toggle по Tab)
    """

    DEFAULT_CONFIG = {
        "width":  1100,
        "height": 580,
        "panels": ["arena"],
    }

    def __init__(self, bridge=None, config_path: str = "config/hud.json"):
        self.bridge = bridge
        self.on_restart = None
        self._logs = SimpleQueue()
        self._config_path = config_path
        self._window = None

    def run(self) -> None:
        from ui.hud_window import HUDWindow

        cfg = self._load_config()
        self._panel_names = cfg["panels"]
        self._window = HUDWindow(
            self.bridge,
            logs=self._logs,
            on_restart=self._restart,
            width=cfg["width"],
            height=cfg["height"],
        )
        self._register_panels(self._panel_names)
        pyglet.app.run()

    # ------------------------------------------------------------------

    def _load_config(self) -> dict:
        try:
            with open(self._config_path) as f:
                return {**self.DEFAULT_CONFIG, **json.load(f)}
        except (FileNotFoundError, json.JSONDecodeError):
            return self.DEFAULT_CONFIG

    def _register_panels(self, panel_names: list[str]) -> None:
        from ui.panels.arena_panel import ArenaPanel

        w = self._window

        builders = {
            "arena": lambda: (Slot.CENTER, ArenaPanel(
                w.batch, w.group_bg, w.group_bar, w.group_text)),
        }

        for name in panel_names:
            if name in builders:
                slot, panel = builders[name]()
                w.layout.add_panel(slot, panel)

    def _restart(self):
        self._logs = SimpleQueue()
        self.on_restart()
        self._window.reset_duel(self.bridge, self._logs)
        self._register_panels(self._panel_names)

    def get_sink(self):
        # The simulation thread only enqueues messages. Pyglet owns the panels.
        return self._logs.put
