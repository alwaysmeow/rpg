"""The two landmarks of the first expedition, drawn in a 1100 x 580 frame."""

from math import sin
from random import Random

from pyglet import shapes

from game.component.navigation import Action
from ui.hud.perks import GOLD, INK
from ui.hud.travel_frame import NIGHT, PAPER, SMOKE, STONE, TravelFrame


EMBER = (239, 135, 80)


class WorldMap(TravelFrame):
    chapel_selected = False

    def resize(self, width, height):
        self._begin(width, height, "World map")
        self._landscape()
        self._landmarks()
        self._rect(50, 111, 1000, 1, (122, 103, 78), 7)
        self._rect(818, 34, 232, 51, GOLD, 7)
        self.button = self._label("Perk tree  [P]", 934, 60, 14, INK, anchor="center")
        self.heading = self._label("", 50, 76, 17, PAPER, serif=True)
        self.hint = self._label("", 50, 40, 12, SMOKE)
        self.select(self.chapel_selected)

    def select(self, chapel):
        self.chapel_selected = chapel
        self.heading.text = "Ruined Chapel" if chapel else "Sanctuary"
        self.can_enter = chapel and Action.ENTER_CHAPEL in self.view.actions
        self.button.text = "Enter  [Enter]" if self.can_enter else "Perk tree  [P]"
        if not chapel and self.view.notice:
            self.hint.text = self.view.notice
        elif self.can_enter:
            self.hint.text = "Beyond the pines, a bell tolls in an empty tower."
        elif self.view.has_perk:
            self.hint.text = "Select the Ruined Chapel to begin your journey."
        else:
            self.hint.text = "Choose a starting perk before you set out."
        self.base_border.color = STONE if chapel else GOLD
        self.chapel_border.color = GOLD if chapel else STONE

    def point_at(self, x, y):
        x, y = self._local(x, y)
        if 818 <= x <= 1050 and 34 <= y <= 85:
            return "enter" if self.can_enter else "perks"
        if 147 <= x <= 363 and 160 <= y <= 340:
            return "base"
        if 716 <= x <= 954 and 231 <= y <= 448:
            return "chapel"
        return None

    def _peak(self, x, y, radius, height, color, layer):
        s = self.scale
        x, y = self.x0 + x * s, self.y0 + y * s
        self.items.append(shapes.Triangle(
            x - radius * s, y, x + radius * s, y, x, y + height * s,
            color=color, batch=self.batch, group=self.groups[layer],
        ))

    def _landscape(self):
        rng = Random(23)
        self._rect(50, 112, 1000, 380, (39, 43, 62), 1)
        for _ in range(76):
            self._rect(rng.randrange(57, 1040), rng.randrange(331, 487),
                       rng.choice((1, 2, 3)), 2, SMOKE, 2)
        for radius, color, layer in ((51, (59, 61, 76), 2), (39, PAPER, 3)):
            self.items.append(shapes.Circle(
                self.x0 + 631 * self.scale, self.y0 + 411 * self.scale,
                radius * self.scale, segments=32, color=color,
                batch=self.batch, group=self.groups[layer],
            ))
        for x, radius, height in ((175, 125, 140), (331, 162, 180), (462, 94, 146),
                                  (593, 130, 96), (752, 141, 130), (926, 124, 170)):
            self._peak(x, 260, radius, height, (66, 70, 87), 4)
            self._peak(x + radius / 3, 260, radius * 0.6, height * 0.68, (53, 56, 76), 4)
        self._rect(50, 112, 1000, 154, (26, 34, 44), 5)
        for x in range(71, 1031, 16):
            h = 70 + 45 * sin(x / 113) + rng.randrange(40)
            self._peak(x, 260, 20, h, (26, 34, 44), 5)
        for x in range(82, 1020, 23):
            h = rng.randrange(60, 145)
            if x < 145 or x > 965:
                h += 50
            self._peak(x, 112, 29, h, NIGHT, 6)
        for i in range(30):
            t = i / 29
            self._rect(323 + t * 420, 227 + 87 * t + 17 * sin(t * 7),
                       6, 3, GOLD, 7)

    def _landmarks(self):
        # Warm tent and beacon on the western bank.
        self._rect(177, 229, 157, 5, GOLD, 6)
        self._peak(244, 234, 63, 84, (134, 83, 61), 6)
        self._peak(227, 234, 46, 84, GOLD, 6)
        self._peak(227, 234, 26, 64, NIGHT, 6)
        self._peak(305, 234, 13, 35, EMBER, 6)
        self._peak(309, 234, 8, 24, PAPER, 6)
        # Broken belfry and candlelit nave.
        self._rect(750, 305, 170, 6, STONE, 6)
        self._rect(771, 311, 120, 45, NIGHT, 6)
        self._peak(814, 356, 53, 44, NIGHT, 6)
        self._rect(857, 345, 39, 68, NIGHT, 6)
        self._peak(876, 413, 25, 38, NIGHT, 6)
        self._rect(875, 438, 3, 24, GOLD, 7)
        self._rect(868, 454, 17, 3, GOLD, 7)
        for x, y in ((784, 325), (830, 325), (872, 377)):
            self._rect(x, y, 8, 18, EMBER, 7)
            self._peak(x + 4, y + 18, 4, 8, GOLD, 7)
        self._rect(803, 311, 17, 31, STONE, 7)
        self._peak(811.5, 342, 8.5, 11, STONE, 7)
        self.base_border = self._marker(255, 186, 216, "Sanctuary")
        self.chapel_border = self._marker(835, 257, 238, "Ruined Chapel")

    def _marker(self, x, y, width, text):
        border = self._rect(x - width / 2, y - 25, width, 50, GOLD, 7)
        self._rect(x - width / 2 + 2, y - 23, width - 4, 46, NIGHT, 8)
        self._label(text, x, y, 16, PAPER, anchor="center", serif=True)
        return border
