import random
import unittest

from engine.system.event.event import EventSystem
from game.component.effect import EffectDuration, Effects
from game.core.command import EffectApplyCommand, EffectRemoveCommand
from game.core.event import DamageEvent, EffectRemoveEvent
from game.world import GameWorld
from ui.logger import Logger


class EffectExpirationTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(1)
        self.world = GameWorld()
        self.world.logger = Logger(self.world, sink=lambda _: None)
        target = self.world.unit_builder.build_from_file("templates/units/flaneur.json")
        self.hits = []
        self.removals = []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(DamageEvent, self.hits.append)
        bus.subscribe(EffectRemoveEvent, self.removals.append)
        self.world.god.create_dot_effect(target, 1, 1)
        self.effect, = self.world.components[EffectDuration]
        self.duration = self.world.get_component(self.effect, EffectDuration)
        self.active = self.world.get_component(target, Effects).set

    def advance(self, steps):
        for _ in range(steps):
            self.world.update(0.25)

    def test_expiration_stops_damage(self):
        self.duration.remaining = 0.6
        self.advance(10)
        self.assertEqual([hit.time for hit in self.hits], [0.25])
        self.assertNotIn(self.effect, self.active)
        self.assertEqual(len(self.removals), 1)

    def test_membership_ends_on_expiration_step(self):
        self.duration.remaining = 0.6
        self.advance(2)
        self.assertIn(self.effect, self.active)
        self.advance(1)
        self.assertNotIn(self.effect, self.active)

    def test_indefinite_effect_can_be_removed_and_reapplied(self):
        self.advance(5)
        self.assertIn(self.effect, self.active)
        self.world.schedule(EffectRemoveCommand(self.effect))
        self.advance(5)
        self.assertEqual([hit.time for hit in self.hits], [0.25, 1.25])
        self.assertNotIn(self.effect, self.active)
        self.world.schedule(EffectApplyCommand(self.effect))
        self.advance(1)
        self.assertIn(self.effect, self.active)
        self.assertEqual(self.hits[-1].time, 2.75)

    def test_tick_at_expiration_precedes_removal(self):
        order = []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(DamageEvent, lambda _: order.append("damage"))
        bus.subscribe(EffectRemoveEvent, lambda _: order.append("remove"))
        self.duration.remaining = 1.25
        self.advance(10)
        self.assertEqual(order, ["damage", "damage", "remove"])
        self.assertEqual([hit.time for hit in self.hits], [0.25, 1.25])
        self.assertNotIn(self.effect, self.active)

    def test_tick_just_after_expiration_is_cancelled(self):
        self.duration.remaining = 1.249
        self.advance(10)
        self.assertEqual([hit.time for hit in self.hits], [0.25])

    def test_final_tick_at_sixty_hz(self):
        delta = 1 / 60
        self.duration.remaining = 1 + delta
        for _ in range(61):
            self.world.update(delta)
        self.assertEqual(len(self.hits), 2)
        self.assertAlmostEqual(self.hits[-1].time, 1 + delta)
        self.assertNotIn(self.effect, self.active)

    def test_expiration_before_first_tick(self):
        self.duration.remaining = 0.1
        self.advance(2)
        self.assertEqual(self.hits, [])
        self.assertNotIn(self.effect, self.active)

    def test_multiple_ticks_at_sixty_hz_without_drift(self):
        delta = 1 / 60
        self.duration.remaining = 3 + delta
        for _ in range(181):
            self.world.update(delta)
        self.assertEqual(len(self.hits), 4)
        for i, hit in enumerate(self.hits):
            self.assertAlmostEqual(hit.time, i + delta)
        self.assertEqual(len(self.removals), 1)
        self.assertNotIn(self.effect, self.active)

    def test_explicit_removal_cancels_pending_expiration(self):
        self.duration.remaining = 1.25
        self.advance(4)
        self.world.schedule(EffectRemoveCommand(self.effect))
        self.advance(6)
        self.assertEqual(len(self.removals), 1)
        self.assertEqual([hit.time for hit in self.hits], [0.25])

    def test_between_step_boundaries(self):
        for lifetime, expected in ((0.599, [0.25]), (0.6, [0.25, 0.6]),
                                   (0.601, [0.25, 0.6]), (0.95, [0.25, 0.6, 0.95])):
            with self.subTest(lifetime=lifetime):
                world = GameWorld()
                world.logger = Logger(world, sink=lambda _: None)
                target = world.unit_builder.build_from_file("templates/units/flaneur.json")
                events = []
                bus = world.get_system(EventSystem).bus
                bus.subscribe(DamageEvent, events.append)
                bus.subscribe(EffectRemoveEvent, events.append)
                world.god.create_dot_effect(target, 1, 0.35)
                effect, = world.components[EffectDuration]
                world.get_component(effect, EffectDuration).remaining = lifetime
                for _ in range(10):
                    world.update(0.25)
                self.assertIsInstance(events[-1], EffectRemoveEvent)
                self.assertEqual([round(e.time, 6) for e in events], expected + [lifetime])
