from math import ceil

import pyglet
from pyglet import shapes

from ui.hud.perks import GOLD, JADE
from ui.hud.travel_frame import NIGHT, PAPER, SMOKE
from ui.hud_constants import FONT_NAME


class ActionBar:
    """Keep the geometry and labels alive between combat snapshots."""

    def __init__(self, spells, width, height):
        self.spells = spells
        self.resize(width, height)

    def center(self, index):
        offset = (index - (len(self.spells) - 1) / 2) * 196
        return self.width / 2 + offset * self.scale, 46 * self.scale

    def slot_at(self, x, y):
        for index in range(len(self.spells)):
            cx, cy = self.center(index)
            if abs(x - cx) <= 92 * self.scale and abs(y - cy) <= 32 * self.scale:
                return index
        return None

    def resize(self, width, height):
        self.width = width
        self.scale = max(1, min(width / 1100, height / 580))
        self.batch = pyglet.graphics.Batch()
        self.groups = [pyglet.graphics.Group(order=i) for i in range(9)]
        self.items = []
        self.slots = []
        self.hovered = None
        for index, spell in enumerate(self.spells):
            cx, cy = self.center(index)
            x, y = cx / self.scale, cy / self.scale
            frame = self._rect(x - 92, y - 32, 184, 64, GOLD, 0)
            self._rect(x - 90, y - 30, 180, 60, (31, 35, 49), 1)
            self._icon(spell.key, x - 49, y)
            shade = self._rect(x - 90, y - 30, 180, 60, (4, 6, 14), 5)
            shade.opacity = 165
            self._label(str(index + 1), x - 78, y, 13, GOLD)
            self._label(spell.key.title(), x + 24, y + 11, 13, PAPER)
            status = self._label("", x + 3, y - 12, 10, SMOKE)
            mode = self._label("", x + 57, y - 12, 9, JADE)
            self.slots.append((frame, shade, status, mode))

        mid = width / (2 * self.scale)
        self.tip = [
            self._rect(mid - 235, 86, 470, 61, GOLD, 7),
            self._rect(mid - 234, 87, 468, 59, NIGHT, 7),
            self._label("", mid, 129, 12, PAPER, 8),
            self._label("", mid, 104, 10, JADE, 8),
        ]
        for item in self.tip:
            item.visible = False
        self.update(self.spells)

    def _rect(self, x, y, width, height, color, layer):
        s = self.scale
        rect = shapes.Rectangle(x*s, y*s, width*s, height*s, color=color,
                                batch=self.batch, group=self.groups[layer])
        self.items.append(rect)
        return rect

    def _label(self, text, x, y, size, color, layer=6):
        label = pyglet.text.Label(
            text, x=x*self.scale, y=y*self.scale, font_name=FONT_NAME,
            font_size=size*self.scale, color=(*color, 255), anchor_x="center",
            anchor_y="center", batch=self.batch, group=self.groups[layer])
        self.items.append(label)
        return label

    def _icon(self, key, x, y):
        s = self.scale

        def disc(dx, dy, radius, color, layer):
            self.items.append(shapes.Circle(
                (x+dx)*s, (y+dy)*s, radius*s, color=color,
                batch=self.batch, group=self.groups[layer]))

        if key == "fireball":
            disc(0, 0, 22, (77, 36, 34), 2)
            for dx, dy, size, color, layer in (
                (0, 17, 12, (238, 81, 37), 3),
                (10, 10, 8, (238, 81, 37), 3),
                (-1, 7, 7, (255, 202, 85), 4),
            ):
                self.items.append(shapes.Triangle(
                    (x-size)*s, (y-4)*s, (x+size)*s, (y-4)*s, (x+dx)*s, (y+dy)*s,
                    color=color, batch=self.batch, group=self.groups[layer]))
                disc(0, -4, size, color, layer)
        else:
            disc(0, 0, 22, (26, 72, 64), 2)
            disc(0, 0, 17, (16, 44, 44), 3)
            self._rect(x-4, y-13, 8, 26, JADE, 4)
            self._rect(x-13, y-4, 26, 8, JADE, 4)
            self._rect(x-4, y-4, 8, 8, (215, 255, 227), 4)

    def hover(self, index):
        if self.hovered == index:
            return
        self.hovered = index
        for item in self.tip:
            item.visible = index is not None
        if index is not None:
            self.tip[2].text = self.spells[index].description
            self.tip[3].text = f"Left click or [{index + 1}] to cast   Right click toggles auto"
        self.update(self.spells)

    def update(self, spells):
        self.spells = spells
        for i, (spell, slot) in enumerate(zip(spells, self.slots)):
            frame, shade, status, mode = slot
            frame.color = JADE if spell.autocast else GOLD if spell.available else (86, 89, 106)
            if self.hovered == i and not spell.autocast:
                frame.color = PAPER
            shade.height = 60 * self.scale * (1 - spell.progress)
            text = "Ready" if spell.available else "Blocked"
            if spell.remaining > 0:
                tenths = max(1, ceil(spell.remaining * 10 - 1e-9))
                text = f"{tenths / 10:.1f}s"
            status.text = text
            status.color = (*(GOLD if spell.available else SMOKE), 255)
            mode.text = "AUTO" if spell.autocast else ""
