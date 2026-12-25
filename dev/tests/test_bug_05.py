import random
import unittest
from unittest.mock import Mock

from engine.core.command import Command
from engine.core.event import BaseEvent
from engine.system.event.event import EventSystem
from engine.system.event.scheduler import CommandScheduler
from game.component.effect import EffectDuration
from game.core.command import EffectApplyCommand, EffectRemoveCommand
from game.core.event import DamageEvent
from game.world import GameWorld
from ui.logger import Logger


class KeyedCommand(Command):
    def unique_key(self):
        return "tick"

    def execute(self, world):
        world.append(self)
        return BaseEvent()


class CancellationTests(unittest.TestCase):
    def test_cancelled_entries_do_not_release_the_replacement(self):
        executed = []
        scheduler = CommandScheduler(executed, Mock())
        for time in (1, 3):
            scheduler.schedule(time, KeyedCommand())
            scheduler.cancel_unique_command("tick")
        replacement = KeyedCommand()
        scheduler.schedule(2, replacement)
        scheduler.process_one(1)
        self.assertEqual(executed, [])
        self.assertIsNone(scheduler.schedule(2, KeyedCommand()))
        scheduler.process_one(2)
        scheduler.process_one(3)
        self.assertEqual(executed, [replacement])
        self.assertIsNotNone(scheduler.schedule(4, KeyedCommand()))

    def damage_times(self, reapply):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(1)
        world = GameWorld()
        world.logger = Logger(world, sink=lambda _: None)
        target = world.unit_builder.build_from_file("templates/units/flaneur.json")
        hits = []
        world.get_system(EventSystem).bus.subscribe(DamageEvent, hits.append)
        world.god.create_dot_effect(target, 1, 1)
        effect = next(iter(world.components[EffectDuration]))
        world.update(0.25)
        if reapply:
            world.schedule(EffectRemoveCommand(effect))
            world.schedule(EffectApplyCommand(effect))
        for _ in range(9):
            world.update(0.25)
        return [hit.time for hit in hits]

    def test_reapply_starts_only_one_new_sequence(self):
        self.assertEqual(self.damage_times(True), [0.25, 0.5, 1.5, 2.5])

    def test_uninterrupted_ticks(self):
        self.assertEqual(self.damage_times(False), [0.25, 1.25, 2.25])
