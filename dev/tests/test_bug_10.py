import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pyglet

from engine.bridge import Bridge
from ui.hud_renderer import HUDRenderer
from ui.layout import Layout, Slot


class EarlyLogTests(unittest.TestCase):
    def test_first_opening_and_later_message(self):
        with patch.object(pyglet.options, "shadow_window", False):
            from ui.hud_window import HUDWindow

        renderer = HUDRenderer(Bridge())
        sink = renderer.get_sink()
        early = ["First", "Second", "Third"]
        for line in early:
            sink(line)

        panel = Mock()
        received = []
        panel.push_line.side_effect = received.append
        window = SimpleNamespace(
            layout=Layout(1100, 580), _bridge=renderer.bridge,
            _fps_acc=0, _fps_frames=0, _fps=0, _fps_label=Mock(), _last_snapshot=None,
            _get_log_panel=lambda: panel,
        )
        window.append_log_line = lambda line: HUDWindow.append_log_line(window, line)
        with patch("ui.hud_window.HUDWindow", return_value=window) as create, \
                patch.object(renderer, "_register_panels"), patch("ui.hud_renderer.pyglet"):
            renderer.run()
        window._logs = create.call_args.kwargs["logs"]
        HUDWindow._tick(window, 1 / 30)
        HUDWindow.toggle_log_panel(window)
        HUDWindow._tick(window, 1 / 30)
        self.assertIs(window.layout.get_panel(Slot.LEFT), panel)
        self.assertEqual(received, early)
        sink("Fourth")
        HUDWindow._tick(window, 1 / 30)
        HUDWindow._tick(window, 1 / 30)
        self.assertEqual(received, early + ["Fourth"])
