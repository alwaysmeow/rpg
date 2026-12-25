import random
import unittest

from engine.system.event.event import EventSystem
from game.core.command import DamageCommand
from game.core.damage_type import DamageType
from game.core.event import CastEvent, DamageEvent, DeathEvent
from game.system.combat import CombatSystem
from game.world import GameWorld
from ui.logger import Logger


class DeadCasterTests(unittest.TestCase):
    def test_dead_units_stop_attacking_while_allies_continue(self):
        self.addCleanup(random.setstate, random.getstate())
        for victim, ally in ((0, 2), (2, 0)):
            with self.subTest(victim=victim):
                random.seed(1)
                world = GameWorld()
                world.logger = Logger(world, sink=lambda _: None)
                units = []
                for _ in range(3):
                    unit = world.unit_builder.build_from_file("templates/units/flaneur.json")
                    world.god.create_autoattack(unit)
                    units.append(unit)
                self.assertEqual(units, [0, 2, 4])
                events = []
                bus = world.get_system(EventSystem).bus
                for event_type in (CastEvent, DamageEvent, DeathEvent):
                    bus.subscribe(event_type, events.append)

                world.get_system(CombatSystem).create_combat([[0, 2], [4]])
                for _ in range(30):
                    world.update(1 / 60)
                self.assertIn(victim, [e.caster_id for e in events if isinstance(e, CastEvent)])
                world.schedule(DamageCommand(4, victim, DamageType.Pure, 100))
                for _ in range(110):
                    world.update(1 / 60)

                death, = [e for e in events if isinstance(e, DeathEvent) and e.victim_id == victim]
                after = events[events.index(death) + 1:]
                casters = [e.caster_id for e in after if isinstance(e, CastEvent)]
                sources = [e.source_id for e in after if isinstance(e, DamageEvent)]
                self.assertNotIn(victim, casters)
                self.assertNotIn(victim, sources)
                self.assertIn(ally, casters)
                self.assertIn(ally, sources)
