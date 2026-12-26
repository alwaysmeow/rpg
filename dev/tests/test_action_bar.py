import random
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pyglet

from game.component.stats import Health
from game.component.target import Target
from game.core.command import CombatEndCommand, ManualCastCommand, ToggleAutocastCommand
from game.system.combat import CombatSystem
from game.tag.tag import Player
from game.world import GameWorld


class ActionBarTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        self.world = world = GameWorld()
        self.player = world.create_entity()
        world.add_tag(self.player, Player)
        world.add_component(self.player, Health(100))
        self.enemy = world.create_entity()
        world.add_component(self.enemy, Health(100))
        world.god.create_heal(self.enemy)
        self.heal = world.god.create_heal(self.player)
        self.fireball = world.god.create_fireball(self.player)
        self.assertFalse(world.build_snapshot().spells)
        self.combat = world.get_system(CombatSystem).create_combat([[self.player], [self.enemy]])
        self.snapshot = self.step()

    def step(self, *commands):
        for command in commands:
            self.world.inputs.put(command)
        self.world.update(1 / 60)
        return self.world.build_snapshot()

    def test_snapshot_matches_cast_rules_and_does_not_change_after_delivery(self):
        initial = self.snapshot
        self.assertEqual([s.key for s in initial.spells], ["heal", "fireball"])
        self.assertTrue(all(s.available and not s.autocast for s in initial.spells))
        self.world.get_component(self.player, Target).unit_id = None
        heal, fireball = self.step().spells
        self.assertTrue(heal.available)
        self.assertFalse(fireball.available)
        current = self.step(ToggleAutocastCommand(self.player, self.heal, initial.encounter))
        self.assertEqual([s.autocast for s in current.spells], [True, False])
        self.assertEqual(current.spells[0].remaining, 6)
        for _ in range(180):
            self.world.update(1 / 60)
        half = self.world.build_snapshot().spells[0]
        self.assertFalse(half.available)
        self.assertAlmostEqual(half.remaining, 3)
        self.assertAlmostEqual(half.progress, 0.5)
        self.assertTrue(initial.spells[0].available)
        self.assertFalse(initial.spells[0].autocast)
        ended = self.step(CombatEndCommand(self.combat))
        self.assertIsNone(ended.encounter)
        self.assertFalse(ended.spells)

    def test_callbacks_route_input_by_slot_without_changing_the_simulation(self):
        with patch.object(pyglet.options, "shadow_window", False):
            from ui.hud_window import ActionBar, HUDWindow
        with patch.object(ActionBar, "resize"):
            bar = ActionBar(self.snapshot.spells, 680, 500)
        bar.width, bar.scale = 680, 1
        inputs = []
        window = SimpleNamespace(_last_snapshot=self.snapshot, _submit=inputs.append,
                                 _action_bar=bar, _map=None, _perks=None, _result=None,
                                 _failure_label=None)
        window._spell_input = HUDWindow._spell_input.__get__(window)
        HUDWindow.on_mouse_press(window, *bar.center(1), pyglet.window.mouse.LEFT, 0)
        HUDWindow.on_key_press(window, pyglet.window.key._1, 0)
        HUDWindow.on_mouse_press(window, *bar.center(0), pyglet.window.mouse.RIGHT, 0)
        HUDWindow.on_key_press(window, pyglet.window.key._3, 0)
        self.assertIsNone(bar.slot_at(340, 46))
        self.assertEqual(inputs, [
            ManualCastCommand(self.player, self.fireball, self.snapshot.encounter),
            ManualCastCommand(self.player, self.heal, self.snapshot.encounter),
            ToggleAutocastCommand(self.player, self.heal, self.snapshot.encounter),
        ])
        self.assertEqual(self.world.build_snapshot().spells, self.snapshot.spells)
        cast = self.step(*inputs)
        self.assertEqual([s.remaining for s in cast.spells], [6, 4])
        self.assertEqual([s.autocast for s in cast.spells], [True, False])
