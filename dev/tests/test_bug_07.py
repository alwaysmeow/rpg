import random
import unittest

from dev.test_scripts import test_script as setup_duel
from engine.system.event.event import EventSystem
from game.component.ability import Cooldown
from game.core.command import DamageCommand
from game.core.damage_type import DamageType
from game.core.event import CastEvent, CooldownUnsetEvent, DeathEvent
from game.world import GameWorld
from ui.logger import Logger


class CooldownTimestampTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        self.world = GameWorld()
        setup_duel(self.world)
        self.world.logger = Logger(self.world, sink=lambda _: None)
        self.ready = []
        self.casts = []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(CooldownUnsetEvent, lambda e: self.ready.append((e, self.world.now())))
        bus.subscribe(CastEvent, self.casts.append)

    def check_first_recast(self, expected_ready, expected_processing):
        event, clock = self.ready[0]
        casts = [cast.time for cast in self.casts if cast.ability_id == event.ability_id]
        self.assertEqual(len(casts), 2)
        self.assertAlmostEqual(event.time, expected_ready)
        self.assertAlmostEqual(clock, expected_processing)
        self.assertEqual(casts[1], clock)

    def test_duel_preserves_original_cast_step(self):
        for _ in range(122):
            self.world.update(1 / 60)
        self.check_first_recast(121 / 60, 122 / 60)

    def test_exact_step_boundary(self):
        self.world.update(0.25)
        ability = self.casts[0].ability_id
        self.world.get_component(ability, Cooldown).effective_regen = 4
        self.world.update(0.25)
        self.check_first_recast(0.5, 0.5)

    def test_partial_step_after_rate_change(self):
        self.world.update(0.25)
        ability = self.casts[0].ability_id
        cooldown = self.world.get_component(ability, Cooldown)
        cooldown.effective_regen = 1
        self.world.update(0.25)
        cooldown.effective_regen = 4
        self.world.update(0.25)
        self.check_first_recast(0.6875, 0.75)

    def test_lethal_damage_does_not_reorder_pending_autocast(self):
        self.world.update(0.25)
        self.world.get_component(1, Cooldown).effective_regen = 4
        events = []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(CastEvent, events.append)
        bus.subscribe(DeathEvent, events.append)
        self.world.schedule(DamageCommand(2, 0, DamageType.Pure, 100), 0.125)
        self.world.update(0.25)
        self.assertEqual([type(e) for e in events], [CastEvent, DeathEvent])
        self.assertEqual(events[0].ability_id, 1)
        self.assertEqual(events[0].time, 0.5)
        self.assertEqual(events[1].victim_id, 0)

    def test_simultaneous_cast_order_is_independent_of_readiness_times(self):
        self.world.update(0.25)
        self.world.get_component(1, Cooldown).effective_regen = 4
        self.world.get_component(3, Cooldown).effective_regen = 8
        self.world.update(0.25)
        self.assertEqual([e.ability_id for e in self.casts if e.time == 0.5], [1, 3])
        self.assertEqual([(e.ability_id, e.time) for e, _ in self.ready], [(1, 0.5), (3, 0.375)])
