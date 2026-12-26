import pyglet
from pyglet import shapes

from ui.hud.perks import JADE
from ui.hud_constants import FONT_NAME


PAPER = (244, 230, 198)
SMOKE = (178, 181, 190)
NIGHT = (14, 17, 26)
STONE = (50, 50, 66)


class TravelFrame:
    """Scale the expedition UI and its hit regions from a shared design frame."""

    def __init__(self, view, width, height):
        self.view = view
        self.resize(width, height)

    def _begin(self, width, height, title):
        self.batch = pyglet.graphics.Batch()
        self.items = []
        self.scale = min(width / 1100, height / 580)
        self.x0 = (width - 1100 * self.scale) / 2
        self.y0 = (height - 580 * self.scale) / 2
        self.groups = [pyglet.graphics.Group(order=i) for i in range(10)]
        self.items.append(shapes.Rectangle(0, 0, width, height, color=NIGHT,
                                           batch=self.batch, group=self.groups[0]))
        self._label(title, 50, 529, 29, PAPER, serif=True)
        self._label(f"{self.view.souls} souls", 1050, 530, 15, JADE, anchor="right")
        self._rect(50, 492, 1000, 1, (122, 103, 78), 7)

    def _local(self, x, y):
        return (x - self.x0) / self.scale, (y - self.y0) / self.scale

    def _label(self, text, x, y, size, color, *, anchor="left", serif=False):
        label = pyglet.text.Label(
            text, x=self.x0 + x * self.scale, y=self.y0 + y * self.scale,
            anchor_x=anchor, anchor_y="center", font_size=size * self.scale,
            font_name=("Georgia", "Times New Roman") if serif else FONT_NAME,
            color=(*color, 255), batch=self.batch, group=self.groups[9],
        )
        self.items.append(label)
        return label

    def _rect(self, x, y, width, height, color, layer):
        item = shapes.Rectangle(self.x0 + x * self.scale, self.y0 + y * self.scale,
                                width * self.scale, height * self.scale, color=color,
                                batch=self.batch, group=self.groups[layer])
        self.items.append(item)
        return item
