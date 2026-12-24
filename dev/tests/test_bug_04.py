import unittest

from game.component.attributes import Strength
from game.component.stats import Armor, Health
from game.core.command import StatsUpdateCommand
from game.core.statref import StatRef
from game.world import GameWorld


class HealthRegenTests(unittest.TestCase):
    def setUp(self):
        self.world = GameWorld()
        self.unit = self.world.unit_builder.build_from_dict({
            "stats": {"health": {}, "strength": 0, "armor": 20}
        })
        self.world.update(1 / 60)
        self.health = self.world.get_component(self.unit, Health)

    def test_initial_regen_uses_calculated_maximum(self):
        self.assertEqual(self.health.effective_max_value, 100)
        self.assertEqual(self.health.effective_regen, 1)

    def test_regen_tracks_increases_and_decreases_in_maximum(self):
        strength = self.world.get_component(self.unit, Strength)
        for value, maximum, regen in [(10, 110, 11.1), (0, 100, 1)]:
            strength.base_value = value
            self.world.schedule(StatsUpdateCommand(self.unit, {StatRef(Strength, "base_value")}))
            self.world.update(1 / 60)
            self.assertEqual(self.health.effective_max_value, maximum)
            self.assertAlmostEqual(self.health.effective_regen, regen)
            self.assertEqual(self.world.get_component(self.unit, Armor).effective_value, 20)
