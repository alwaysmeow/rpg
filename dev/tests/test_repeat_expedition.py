import random
import unittest

from app import GameApp
from engine.system.event.event import EventSystem
from game.component.combat import CombatParticipation, Duel
from game.component.navigation import Action, Screen
from game.component.stats import Health
from game.core.command import LearnPerkCommand, MoveCommand, NavigateCommand
from game.core.event import CombatStartEvent, DamageEvent, DeathEvent, PerkLearnedEvent
from game.tag.tag import Dead


class RepeatExpeditionTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        self.app = GameApp()
        self.world = self.app.world
        self.hero = self.world.build_snapshot().player_id
        self.enemy = self.world.get_component(self.hero, Duel).opponent_id
        self.starts, self.hits, self.deaths, self.purchases = [], [], [], []
        self.bus = self.world.get_system(EventSystem).bus
        self.bus.subscribe(CombatStartEvent, self.record_start)
        self.bus.subscribe(DamageEvent, self.hits.append)
        self.bus.subscribe(DeathEvent, self.deaths.append)
        self.bus.subscribe(PerkLearnedEvent, self.purchases.append)
        self.listeners = self.listener_counts()

    def listener_counts(self):
        return {kind: len(callbacks) for kind, callbacks in self.bus._listeners.items()}

    def record_start(self, event):
        health = self.world.get_component(self.enemy, Health)
        self.assertEqual(health.value, health.effective_max_value)
        self.assertFalse(self.world.has_tag(self.enemy, Dead))
        self.assertEqual(event.teams, [[self.enemy], [self.hero]])
        self.starts.append(event)

    def step(self, *commands):
        for command in commands:
            self.app.renderer.submit(command)
        self.world.update(1 / 60)
        return self.world.build_snapshot().navigation

    def buy(self, key, balance):
        tree = self.step(NavigateCommand(self.hero, Action.OPEN_PERKS))
        self.assertEqual(tree.screen, Screen.PERKS)
        self.assertEqual(tree.souls, balance)
        purchase = LearnPerkCommand(self.hero, key)
        self.step(purchase, purchase)
        outside = self.step(NavigateCommand(self.hero, Action.CLOSE_PERKS))
        self.assertEqual(outside.screen, Screen.MAP)
        self.assertEqual(outside.souls, 0)
        self.assertEqual([e.key for e in self.purchases].count(key), 1)

    def trip(self, previous_move=None):
        entrance = self.step(NavigateCommand(self.hero, Action.ENTER_CHAPEL))
        if previous_move:
            self.assertIs(self.step(previous_move).room, entrance.room)
        hall = self.step(MoveCommand(self.hero, entrance.room.revision, 0))
        enter_altar = MoveCommand(self.hero, hall.room.revision, 0)
        self.hits.clear()
        fight = self.step(enter_altar, enter_altar)
        self.assertEqual(fight.screen, Screen.COMBAT)
        self.assertEqual(self.world.build_snapshot().duel_time, 0)
        for _ in range(1200):
            self.world.update(1 / 60)
        won = self.world.build_snapshot().navigation
        self.assertEqual(won.screen, Screen.EXPLORE)
        self.assertEqual(won.room.name, "Desecrated Altar")
        self.assertEqual(won.souls, 10)
        hall = self.step(MoveCommand(self.hero, won.room.revision, 1))
        entrance = self.step(MoveCommand(self.hero, hall.room.revision, 2))
        self.assertEqual(entrance.room.name, "Entrance")
        outside = self.step(NavigateCommand(self.hero, Action.LEAVE_CHAPEL))
        self.assertEqual(outside.screen, Screen.MAP)
        self.assertEqual(outside.souls, 10)
        self.assertEqual(self.listener_counts(), self.listeners)
        self.assertEqual(set(self.world.components[CombatParticipation]), {self.hero, self.enemy})
        return enter_altar, [e for e in self.hits if e.source_id == self.hero]

    def two_trips(self, upgrade):
        self.buy("bloodlust", 0)
        old_move, first = self.trip()
        self.buy(upgrade, 10)
        entities = self.world.entities.copy()
        _, second = self.trip(old_move)
        self.assertEqual(self.world.entities, entities)
        self.assertEqual(len(self.starts), 2)
        self.assertEqual([e.victim_id for e in self.deaths], [self.enemy, self.enemy])
        self.assertEqual([e.key for e in self.purchases], ["bloodlust", upgrade])
        return first, second

    def test_heavy_blows_increase_damage_per_hit(self):
        first, second = self.two_trips("heavy")
        self.assertGreater(second[0].amount, first[0].amount)
        self.assertLess(len(second), len(first))

    def test_quick_strikes_reduce_time_between_hits(self):
        first, second = self.two_trips("quick")
        self.assertLess(second[1].time - second[0].time, first[1].time - first[0].time)
