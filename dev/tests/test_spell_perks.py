import random
import unittest

from app import GameApp
from game.component.combat import Duel
from game.component.navigation import Action, Screen
from game.component.perks import LearnedPerks, Perk
from game.component.souls import Souls
from game.component.stats import Health
from game.core.command import (
    DeathCommand, LearnPerkCommand, ManualCastCommand, MoveCommand, NavigateCommand,
    ToggleAutocastCommand,
)
from game.core.damage_type import DamageType
from game.core.event import DamageEvent, ResourceRestoreEvent
from game.system.combat import CombatSystem
from game.tag.tag import Ability, Attack, Autocast


class SpellPerkTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        self.app = GameApp()
        self.world = self.app.world
        self.hero = self.world.build_snapshot().player_id
        self.enemy = self.world.get_component(self.hero, Duel).opponent_id
        self.souls = self.world.get_component(self.hero, Souls)
        self.learned = self.world.get_component(self.hero, LearnedPerks).by_key

    def step(self, *commands):
        for command in commands:
            self.app.renderer.submit(command)
        self.world.update(1 / 60)
        return self.world.build_snapshot().navigation

    def buy(self, *keys):
        self.step(*(LearnPerkCommand(self.hero, key) for key in keys))

    def navigate(self, action):
        return self.step(NavigateCommand(self.hero, action))

    def spell(self, key):
        return self.world.get_component(self.learned[key], Perk).ability_id

    def test_map_only_starter_and_balance_checks(self):
        self.souls.amount = 20
        self.navigate(Action.OPEN_PERKS)
        self.buy("heal", "fireball")
        self.assertFalse(self.learned)
        self.buy("vampirism")
        self.navigate(Action.CLOSE_PERKS)
        self.buy("fireball")
        self.navigate(Action.ENTER_CHAPEL)
        self.buy("heal")
        self.assertEqual(self.souls.amount, 20)
        self.navigate(Action.LEAVE_CHAPEL)
        self.navigate(Action.OPEN_PERKS)
        self.souls.amount = 9
        self.buy("heal", "fireball")
        self.assertEqual(self.souls.amount, 9)
        self.assertEqual(set(self.learned), {"vampirism"})

    def test_heal_then_fireball_with_attack_exclusion(self):
        self.souls.amount = 40
        self.navigate(Action.OPEN_PERKS)
        self.buy("vampirism", "heal", "quick", "heavy", "fireball")
        self.assertEqual(set(self.learned), {"vampirism", "quick", "heal", "fireball"})
        self.assertEqual(self.souls.amount, 10)
        self.assertEqual(self.world.query_by_tag(Ability) - self.world.query_by_tag(Attack),
                         {self.spell("fireball"), self.spell("heal")})

    def fight(self):
        room = self.navigate(Action.ENTER_CHAPEL)
        for _ in range(2):
            room = self.step(MoveCommand(self.hero, room.room.revision, 0))
        self.assertEqual(room.screen, Screen.COMBAT)

    def test_grants_work_once_survive_revisit_and_retire_on_defeat(self):
        self.souls.amount = 40
        self.navigate(Action.OPEN_PERKS)
        self.buy("bloodlust", "fireball", "fireball", "heal", "heal")
        self.assertEqual(self.souls.amount, 20)
        fireball, heal = self.spell("fireball"), self.spell("heal")
        self.navigate(Action.CLOSE_PERKS)
        self.fight()
        combat = self.world.get_system(CombatSystem)
        encounter = combat.active_encounter(self.hero)
        hits, restores = [], []
        combat.subscribe(DamageEvent, hits.append)
        combat.subscribe(ResourceRestoreEvent, restores.append)
        self.world.get_component(self.hero, Health).value = 50
        self.step(ManualCastCommand(self.hero, fireball, encounter),
                  ManualCastCommand(self.hero, heal, encounter))
        self.assertEqual([(e.damage_type, e.amount) for e in hits], [(DamageType.Magic, 30)])
        self.assertEqual([e.resource[Health] for e in restores], [20])
        room = self.step(DeathCommand(self.enemy, self.hero))
        for index in (1, 2):
            room = self.step(MoveCommand(self.hero, room.room.revision, index))
        self.navigate(Action.LEAVE_CHAPEL)
        self.navigate(Action.OPEN_PERKS)
        self.buy("heal", "fireball")
        self.assertEqual(self.souls.amount, 30)
        self.assertEqual((self.spell("fireball"), self.spell("heal")), (fireball, heal))
        self.navigate(Action.CLOSE_PERKS)
        self.fight()
        self.assertEqual(self.world.query_by_tag(Ability) - self.world.query_by_tag(Attack),
                         {fireball, heal})
        direct = self.world.god.create_heal(self.enemy)
        self.step(DeathCommand(self.hero, self.enemy))
        self.assertFalse(self.learned)
        self.assertEqual(self.world.query_by_tag(Ability) - self.world.query_by_tag(Attack), {direct})
        for spell in (fireball, heal):
            self.assertNotIn(spell, self.world.entities)
            self.assertFalse(any(spell in table for table in self.world.components.values()))

    def test_autocast_survives_repeat_expedition_until_defeat(self):
        self.souls.amount = 20
        self.navigate(Action.OPEN_PERKS)
        self.buy("bloodlust", "fireball", "heal")
        self.navigate(Action.CLOSE_PERKS)
        self.fight()
        combat = self.world.get_system(CombatSystem)
        hits = []
        combat.subscribe(DamageEvent, hits.append)
        fireball = self.spell("fireball")
        self.step(ToggleAutocastCommand(self.hero, fireball, combat.active_encounter(self.hero)))
        room = self.step(DeathCommand(self.enemy, self.hero))
        for index in (1, 2):
            room = self.step(MoveCommand(self.hero, room.room.revision, index))
        self.navigate(Action.LEAVE_CHAPEL)
        self.assertEqual(self.world.query_by_tag(Autocast), {fireball})
        self.fight()
        self.assertFalse(self.world.has_tag(self.spell("heal"), Autocast))
        for _ in range(240):
            self.world.update(1 / 60)
        self.assertEqual([e.amount for e in hits if e.damage_type == DamageType.Magic], [30, 30])
        self.step(DeathCommand(self.hero, self.enemy))
        self.assertFalse(self.world.query_by_tag(Autocast))
        self.souls.amount = 10
        self.navigate(Action.OPEN_PERKS)
        self.buy("bloodlust", "fireball")
        self.assertNotEqual(self.spell("fireball"), fireball)
        self.assertFalse(self.world.has_tag(self.spell("fireball"), Autocast))
