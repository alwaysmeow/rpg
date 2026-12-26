from textwrap import wrap

from pyglet import shapes

from game.component.navigation import Action
from ui.hud.perks import GOLD, JADE
from ui.hud.travel_frame import NIGHT, PAPER, SMOKE, STONE, TravelFrame


class Exploration(TravelFrame):
    def resize(self, width, height):
        room = self.view.room
        self._begin(width, height, room.location)
        self._label(room.name, 50, 427, 26, GOLD, serif=True)
        for i, line in enumerate(wrap(room.description, width=48)):
            self._label(line, 50, 372 - 29 * i, 15, PAPER, serif=True)
        self._label("PASSAGES", 50, 249, 12, SMOKE)
        if self.view.notice:
            self._label(self.view.notice, 581, 249, 13, JADE, anchor="right")
        self.buttons = []
        for i, route in enumerate(room.exits):
            self._button(route.destination or route.label, i)
        if Action.LEAVE_CHAPEL in self.view.actions:
            self._button("Return to world map", Action.LEAVE_CHAPEL)
        self._chart(room)

    def _button(self, label, action):
        i = len(self.buttons)
        y = 201 - i * 65
        self._rect(50, y - 26, 531, 52, STONE, 1)
        button = self._rect(52, y - 24, 527, 48, (25, 30, 42), 2)
        self._label(str(i + 1), 81, y, 14, GOLD, anchor="center")
        self._label(label, 114, y, 15, PAPER, serif=True)
        self._label(">", 550, y, 15, GOLD, anchor="center")
        self.buttons.append((button, action))

    def point_at(self, x, y):
        for button, action in self.buttons:
            if (x, y) in button:
                return action
        return None

    def _chart(self, room):
        self._rect(626, 45, 424, 407, (23, 28, 40), 1)
        self._label("EXPLORED", 658, 418, 12, SMOKE)
        self._label("You are here", 1019, 418, 11, JADE, anchor="right")
        self._rect(884, 414, 8, 8, JADE, 2)
        points = [(640 + 396 * n.x, 101 + 300 * n.y) for n in room.landmarks]
        for a, b in room.edges:
            coords = [c for idx in (a, b) for c in points[idx]]
            self.items.append(shapes.Line(
                self.x0 + coords[0] * self.scale, self.y0 + coords[1] * self.scale,
                self.x0 + coords[2] * self.scale, self.y0 + coords[3] * self.scale,
                thickness=2 * self.scale, color=(101, 100, 103),
                batch=self.batch, group=self.groups[2],
            ))
        for node, (x, y) in zip(room.landmarks, points):
            color = JADE if node.current else PAPER
            self._rect(x - 9, y - 9, 18, 18, color, 3)
            self._rect(x - 6, y - 6, 12, 12, NIGHT, 4)
            if node.current:
                self._rect(x - 3, y - 3, 6, 6, color, 5)
            self._rect(x - 85, y - 50, 170, 30, (23, 28, 40), 3)
            self._label(node.name, x, y - 35, 13, color, serif=True, anchor="center")
