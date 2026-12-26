import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pyglet

from ui.layout import Layout, Slot


class OverlayTests(unittest.TestCase):
    def test_only_visible_overlays_block_card_selection(self):
        with patch.object(pyglet.options, "shadow_window", False):
            from ui.hud_window import HUDWindow, ArenaPanel

        layout = Layout(1100, 580)
        arena = Mock(spec=ArenaPanel)
        arena.unit_at.side_effect = lambda x, y: 0 if x == 300 else 2
        layout.add_panel(Slot.CENTER, arena)
        window = SimpleNamespace(layout=layout, _map=None, _failure_label=None, _perks=None,
                                 _result=None, _action_bar=None, _toggle_stats_panel=Mock())
        for slot, x, unit in ((Slot.LEFT, 300, 0), (Slot.RIGHT, 800, 2)):
            with self.subTest(slot=slot):
                panel = Mock()
                panel.on_mouse_press.return_value = False
                layout.add_panel(slot, panel)
                window._toggle_stats_panel.reset_mock()
                HUDWindow.on_mouse_press(window, x, 400, pyglet.window.mouse.RIGHT, 0)
                window._toggle_stats_panel.assert_not_called()
                layout.remove_panel(slot)
                HUDWindow.on_mouse_press(window, x, 400, pyglet.window.mouse.RIGHT, 0)
                window._toggle_stats_panel.assert_called_once_with(unit)
