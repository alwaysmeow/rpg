import pyglet

from ui.hud_constants import FONT_NAME


GOLD = (236, 193, 113)
JADE = (126, 223, 186)
MUTED = (150, 152, 172)
INK = (20, 20, 32)


class PerkScreen:
    def __init__(self, snapshot, width, height, *, return_to_map=False):
        self.return_to_map = return_to_map
        self.souls, self.nodes = snapshot
        self.ready = any(node.learned for node in self.nodes)
        self.resize(width, height)

    def resize(self, width, height):
        self.batch = pyglet.graphics.Batch()
        self.items = []
        self.buttons = {}
        self.fight = None
        groups = [pyglet.graphics.Group(order=i) for i in range(4)]
        self.items.append(pyglet.shapes.Rectangle(
            0, 0, width, height, color=INK, batch=self.batch, group=pyglet.graphics.Group(order=-1)))
        scale = max(1, min(width / 1100, height / 580))
        width, height = width / scale, height / scale
        cx = width / 2

        def label(text, x, y, size, color, max_width=None):
            item = pyglet.text.Label(
                text, font_name=FONT_NAME, font_size=size * scale, color=(*color, 255),
                x=x * scale, y=y * scale, anchor_x="center", anchor_y="center",
                batch=self.batch, group=groups[3])
            if max_width and item.content_width > max_width * scale:
                item.font_size *= max_width * scale / item.content_width
            self.items.append(item)

        def box(x, y, w, h, color, order):
            shape = pyglet.shapes.RoundedRectangle(
                (x - w / 2) * scale, (y - h / 2) * scale,
                w * scale, h * scale, radius=8 * scale, color=color,
                batch=self.batch, group=groups[order])
            self.items.append(shape)
            return shape

        label("MEOWMEOW   /   PERK TREE", cx, height - 42, 19, GOLD)
        label(f"{self.souls} souls", cx, height - 79, 14, JADE)
        levels = {}
        while len(levels) < len(self.nodes):
            layer = [n for n in self.nodes if n.key not in levels
                     and all(p in levels for p in n.parents)]
            if not layer:
                raise ValueError("Perk layout requires acyclic paths")
            for node in layer:
                levels[node.key] = 1 + max((levels[p] for p in node.parents), default=-1)

        rows = max(levels.values()) + 1
        positions = {}
        for row in range(rows):
            nodes = [n for n in self.nodes if levels[n.key] == row]
            spacing = min(390, width / len(nodes))
            y = height - 100 - (row + 0.5) * (height - 210) / rows
            for i, node in enumerate(nodes):
                x = cx + spacing * (i - (len(nodes) - 1) / 2)
                positions[node.key] = x, y, min(306, spacing - 12)

        for node in self.nodes:
            x, y, card_width = positions[node.key]
            for parent in node.parents:
                active = any(n.key == parent and n.learned for n in self.nodes)
                px, py, _ = positions[parent]
                self.items.append(pyglet.shapes.Line(
                    px * scale, py * scale, x * scale, y * scale, thickness=2 * scale,
                    color=JADE if active and (node.available or node.learned) else (62, 63, 84),
                    batch=self.batch, group=groups[0]))
            accent = JADE if node.learned else GOLD if node.available else MUTED
            card = box(x, y, card_width, 110, accent, 1)
            box(x, y, card_width - 4, 106, (33, 33, 49), 2)
            label(node.name, x, y + 29, 15, accent, card_width - 14)
            label(node.description, x, y, 11, (224, 222, 231), card_width - 14)
            label(node.status, x, y - 30, 11, accent, card_width - 14)
            if node.available:
                self.buttons[node.key] = card

        if self.return_to_map:
            self.back = box(cx, 75, 246, 40, GOLD, 1)
            label("World map  [Esc]", cx, 75, 14, INK)
        elif self.ready:
            self.fight = box(cx, 75, 246, 40, GOLD, 1)
            label("Fight  [Enter]", cx, 75, 14, INK)
        hint = "Choose one starter. Both spells can be learned."
        if self.ready:
            hint = "Choose one attack upgrade. Both spells can be learned."
        if self.ready and not self.buttons:
            hint = "Fight to earn souls."
        if all(n.learned or n.status == "Excluded" for n in self.nodes):
            hint = "All available perks learned."
        label(hint, cx, 27, 11, MUTED)
