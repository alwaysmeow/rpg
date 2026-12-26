import unittest
from unittest.mock import patch

from dev.test_scripts import test_script as prepare_duel
from game.component.ability import Owner
from game.component.modifier import SourceModifiers, TargetModifiers
from game.component.perks import LearnedPerks, Perk
from game.component.souls import Souls
from game.component.stats import AttackDamage, AttackDelay, Health
from game.core.command import DeathCommand, LearnPerkCommand, StartDuelCommand
from game.core.event import DamageEvent, PerkLearnedEvent, ResourceRestoreEvent
from game.system.perks import PerkDefinition, PerkSystem
from game.system.resource import ResourceSystem
from game.world import GameWorld
from ui.logger import Logger


class PerkTests(unittest.TestCase):
    def setUp(self):
        self.world = GameWorld()
        self.world.logger = Logger(self.world, sink=lambda _: None)
        self.hero = prepare_duel(self.world, prepare=True)
        self.system = self.world.get_system(PerkSystem)
        self.learned = self.world.get_component(self.hero, LearnedPerks).by_key
        self.souls = self.world.get_component(self.hero, Souls)
        self.step()

    def step(self, *commands):
        for command in commands:
            self.world.inputs.put(command)
        self.world.update(1 / 60)

    def learn(self, key):
        self.step(LearnPerkCommand(self.hero, key))

    def test_idle_menu_reuses_availability_without_scanning_definitions(self):
        self.assertNotIn(PerkDefinition, self.world.components)
        with patch.object(self.system, "_blocked", wraps=self.system._blocked) as check:
            initial = self.world.build_snapshot().perks
            self.assertEqual(check.call_count, len(self.system.perks))
            check.reset_mock()
            for _ in range(60):
                self.step()
                self.assertIs(self.world.build_snapshot().perks, initial)
            check.assert_not_called()

    def test_availability_tracks_free_purchase_and_soul_changes(self):
        def available():
            return {node.key for node in self.world.build_snapshot().perks[1] if node.available}

        self.assertEqual(available(), {"bloodlust", "vampirism"})
        self.learn("bloodlust")
        self.assertEqual(available(), set())
        self.souls.amount = 10
        self.assertEqual(available(), {"quick", "heavy", "fireball", "heal"})
        before = self.system.snapshot(self.hero)
        self.souls.amount = 9
        self.learn("quick")
        self.assertNotIn("quick", self.learned)
        self.assertEqual(available(), set())
        self.assertEqual(before[0], 10)
        self.souls.amount = 10
        self.learn("quick")
        self.assertEqual(available(), set())
        self.assertEqual(self.system.snapshot(self.hero)[0], 0)

    def test_cache_is_local_to_unit_and_detects_replaced_perks(self):
        other = self.world.create_entity()
        self.world.add_component(other, LearnedPerks())
        self.world.add_component(other, Souls())
        original = self.system.snapshot(other)
        self.learn("bloodlust")
        self.step(LearnPerkCommand(other, "vampirism"))
        first = self.system.snapshot(self.hero)
        second = self.system.snapshot(other)
        self.assertNotEqual(first, second)
        self.assertNotEqual(original, second)
        self.assertIs(self.system.snapshot(self.hero), first)
        self.world.add_component(self.hero, LearnedPerks({"vampirism": self.learned["bloodlust"]}))
        self.assertEqual(self.system.snapshot(self.hero), second)

    def test_purchase_checks_and_exclusions(self):
        events = []
        self.system.subscribe(PerkLearnedEvent, events.append)
        self.souls.amount = 20
        old = self.world.build_snapshot()
        for key in ("missing", "quick", "vampirism", "bloodlust", "heavy", "quick", "heavy"):
            self.learn(key)
        self.assertEqual([e.key for e in events], ["vampirism", "heavy"])
        self.assertEqual(set(self.learned), {"vampirism", "heavy"})
        self.assertEqual(self.souls.amount, 10)
        self.assertEqual(old.entities[self.hero]["LearnedPerks"]["by_key"], {})
        self.assertEqual(self.world.now(), 0)

    def test_modifier_source_and_owner(self):
        self.souls.amount = 10
        self.learn("bloodlust")
        self.learn("heavy")
        perk = self.learned["heavy"]
        self.assertEqual(self.world.get_component(perk, Perk).key, "heavy")
        self.assertEqual(self.world.get_component(perk, Owner).unit_id, self.hero)
        source = self.world.get_component(perk, SourceModifiers).map[AttackDamage]
        target = self.world.get_component(self.hero, TargetModifiers).map[AttackDamage]
        self.assertEqual(len(source), 1)
        self.assertEqual(source, target)
        damage = self.world.get_component(self.hero, AttackDamage)
        self.assertEqual((damage.base_value, damage.effective_value), (100, 150))

    def test_insufficient_souls_and_no_learning_in_combat(self):
        self.step(StartDuelCommand(self.hero))
        self.assertIsNotNone(self.world.build_snapshot().perks)
        self.learn("bloodlust")
        self.souls.amount = 9
        self.learn("quick")
        self.assertEqual(self.souls.amount, 9)
        self.souls.amount = 10
        self.step(StartDuelCommand(self.hero))
        self.learn("quick")
        self.assertEqual(set(self.learned), {"bloodlust"})
        self.assertEqual(self.souls.amount, 10)

    def test_kill_reward_once_and_upgrade_in_next_duel(self):
        self.learn("bloodlust")
        self.step(StartDuelCommand(self.hero))
        enemy = min(self.world.components[Health])
        self.assertEqual(enemy, 0)
        self.step(DeathCommand(enemy, self.hero), DeathCommand(enemy, self.hero))
        self.assertEqual(self.souls.amount, 10)
        self.learn("quick")
        self.learn("heavy")
        self.step(StartDuelCommand(self.hero))
        self.assertAlmostEqual(self.world.get_component(self.hero, AttackDelay).effective_value, 10 / 3)
        self.assertEqual(self.souls.amount, 0)
        self.step(DeathCommand(enemy, self.hero))
        self.assertEqual(self.souls.amount, 10)

    def test_heal_event_reports_only_whole_health_actually_restored(self):
        self.world.get_component(self.hero, Health).value = 96.25
        event = self.world.get_system(ResourceSystem).resource_restore(self.hero, {Health: 10})
        self.assertEqual(event.resource[Health], 3)

    @patch("game.system.damage.random", return_value=0.5)
    def check_healing(self, start, _random):
        hits, heals = [], []
        self.system.subscribe(DamageEvent, hits.append)
        self.system.subscribe(ResourceRestoreEvent, heals.append)
        self.souls.amount = 10
        self.learn(start)
        self.learn("heavy")
        self.step(StartDuelCommand(self.hero))
        health = self.world.get_component(self.hero, Health)
        health.value = 55
        for _ in range(320):
            before = health.value
            self.step()
            if len(heals) == 2:
                break
        self.assertEqual(len(heals), 2)
        damage = [hit.amount for hit in hits if hit.source_id == self.hero]
        self.assertEqual(len(damage), 2)
        expected = 3 if start == "bloodlust" else int(damage[-1] * 0.2)
        self.assertEqual(heals[-1].resource[Health], expected)
        self.assertAlmostEqual(health.value - before, expected + health.effective_regen / 60)

    def test_bloodlust(self):
        self.check_healing("bloodlust")

    def test_vampirism(self):
        self.check_healing("vampirism")
