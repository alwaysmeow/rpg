import random
import unittest

from engine.system.event.event import EventSystem
from game.component.stats import Health
from game.core.command import DamageCommand
from game.core.damage_type import DamageType
from game.core.event import DamageEvent, DeathEvent
from game.world import GameWorld


class DamageDeathTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(1)
        self.world = GameWorld()
        self.target = self.world.create_entity()
        self.world.add_component(self.target, Health(100))
        self.source = self.world.create_entity()
        self.deaths = []
        self.hits = []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(DeathEvent, self.deaths.append)
        bus.subscribe(DamageEvent, self.hits.append)

    def test_simultaneous_hits_credit_first_lethal_source_once(self):
        for source in (self.source, self.world.create_entity()):
            self.world.schedule(DamageCommand(source, self.target, DamageType.Pure, 100))
        self.world.update(1 / 60)
        self.assertEqual([hit.amount for hit in self.hits], [100, 0])
        self.assertEqual([event.killer_id for event in self.deaths], [self.source])

    def test_periodic_damage_only_kills_once(self):
        self.world.god.create_dot_effect(self.target, 50, 0.1)
        self.world.update(1 / 60)
        self.assertEqual(self.deaths, [])
        for _ in range(20):
            self.world.update(1 / 60)
        self.assertEqual([hit.amount for hit in self.hits[:3]], [50, 50, 0])
        self.assertEqual([event.victim_id for event in self.deaths], [self.target])
