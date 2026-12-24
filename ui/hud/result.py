from __future__ import annotations

import pyglet

from ui.color import Color
from ui.hud_constants import FONT_NAME


def result_title(snapshot) -> str | None:
    for combat_id, entity in snapshot.entities.items():
        state = entity.get("CombatState")
        if state is None or state["active"]:
            continue
        winner = state["winner"]
        if winner is None:
            return "Draw"

        names = []
        for unit in snapshot.entities.values():
            member = unit.get("CombatParticipation")
            if member and member["combat_id"] == combat_id and member["team_index"] == winner:
                names.append(unit.get("Name", {}).get("name"))
        name = names[0] if len(names) == 1 and names[0] else f"Team {winner + 1}"
        return f"{name} wins!"
    return None


class ResultScreen:
    def __init__(self, title: str, width: int, height: int):
        self.batch = pyglet.graphics.Batch()
        background = pyglet.graphics.Group(order=0)
        foreground = pyglet.graphics.Group(order=1)
        text = pyglet.graphics.Group(order=2)
        self._panel = pyglet.shapes.RoundedRectangle(
            0, 0, 410, 180, radius=14, color=Color.COMBAT_LABEL.rgb,
            batch=self.batch, group=background,
        )
        self._button = pyglet.shapes.RoundedRectangle(
            0, 0, 266, 46, radius=8, color=Color.COMBAT_BG.rgb,
            batch=self.batch, group=foreground,
        )
        style = dict(font_name=FONT_NAME, anchor_x="center", anchor_y="center",
                     batch=self.batch, group=text)
        self._caption = pyglet.text.Label("BATTLE OVER", font_size=13,
                                         color=Color.COMBAT_BG.rgba, **style)
        self._title = pyglet.text.Label(title, font_size=24, **style)
        self._action = pyglet.text.Label("Play again  [R]", font_size=16,
                                        color=Color.COMBAT_LABEL.rgba, **style)
        self.resize(width, height)

    def resize(self, width: int, height: int):
        cx = width // 2
        cy = max(90, height // 3)
        self._panel.position = cx - 205, cy - 90
        self._button.position = cx - 133, cy - 70
        self._caption.x, self._caption.y = cx, cy + 56
        self._title.x, self._title.y = cx, cy + 13
        self._action.x, self._action.y = cx, cy - 47

    def restart_at(self, x, y):
        return (x, y) in self._button
