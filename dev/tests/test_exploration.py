import random
import unittest

from app import GameApp
from engine.system.event.event import EventSystem
from game.component.ability import CastTime, Owner
from game.component.combat import Duel
from game.component.modifier import ModifierData
from game.component.perks import LearnedPerks, Perk
from game.component.souls import Souls
from game.component.stats import AttackDamage
from game.core.command import DamageCommand
from game.core.damage_type import DamageType
from game.core.event import AttackEvent, CombatStartEvent, CombatEndEvent
from game.tag.tag import Autocast
from game.component.navigation import Action, Screen
from game.core.command import LearnPerkCommand, MoveCommand, NavigateCommand, StartDuelCommand


class ExplorationTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        self.app = GameApp()
        self.world = self.app.world
        self.hero = self.world.build_snapshot().player_id
        self.enemy = self.world.get_component(self.hero, Duel).opponent_id
        self.starts, self.ends, self.attacks = [], [], []
        bus = self.world.get_system(EventSystem).bus
        bus.subscribe(CombatStartEvent, self.starts.append)
        bus.subscribe(CombatEndEvent, self.ends.append)
        bus.subscribe(AttackEvent, self.attacks.append)

    def step(self, *commands):
        for command in commands:
            self.app.renderer.submit(command)
        self.world.update(1 / 60)
        return self.world.build_snapshot().navigation

    def enter(self):
        return self.step(NavigateCommand(self.hero, Action.OPEN_PERKS),
                         LearnPerkCommand(self.hero, "bloodlust"),
                         NavigateCommand(self.hero, Action.CLOSE_PERKS),
                         NavigateCommand(self.hero, Action.ENTER_CHAPEL))

    def move(self, view, index):
        return self.step(MoveCommand(self.hero, view.room.revision, index))

    def test_only_connected_exits_and_no_double_move(self):
        self.assertEqual(self.step(NavigateCommand(self.hero, Action.ENTER_CHAPEL)).screen, Screen.MAP)
        entrance = self.enter()
        self.assertEqual(entrance.room.name, "Entrance")
        self.assertNotIn("Main Hall", repr(entrance))
        for index in (-1, 1, "altar"):
            self.assertIs(self.move(entrance, index).room, entrance.room)
        first = MoveCommand(self.hero, entrance.room.revision, 0)
        hall = self.step(first, first)
        self.assertEqual(hall.room.name, "Main Hall")
        self.assertNotIn("Sacristy", repr(hall))
        self.assertNotIn("Desecrated Altar", repr(hall))
        self.assertEqual([e.destination for e in hall.room.exits], [None, None, "Entrance"])
        self.assertEqual(hall.room.edges, ((0, 1),))
        self.assertFalse(hall.actions)
        unchanged = self.step(NavigateCommand(self.hero, Action.LEAVE_CHAPEL),
                              NavigateCommand(self.hero, Action.OPEN_PERKS),
                              NavigateCommand(self.hero, Action.ENTER_CHAPEL),
                              StartDuelCommand(self.hero))
        self.assertIs(unchanged.room, hall.room)
        back = self.move(hall, 2)
        self.assertEqual(back.room.exits[0].destination, "Main Hall")
        self.assertIs(self.step(first).room, back.room)
        outside = self.step(NavigateCommand(self.hero, Action.LEAVE_CHAPEL))
        self.assertEqual(outside.screen, Screen.MAP)
        self.assertIsNone(outside.room)
        again = self.step(NavigateCommand(self.hero, Action.ENTER_CHAPEL))
        self.assertIsNone(again.room.exits[0].destination)
        self.assertIs(self.step(first).room, again.room)
        self.assertEqual(self.world.now(), 0)

    def test_full_visit_and_backtrack(self):
        entrance = self.enter()
        hall = self.move(entrance, 0)
        vestry = self.move(hall, 1)
        self.assertEqual(vestry.room.name, "Sacristy")
        self.assertIsNone(vestry.room.exits[0].destination)
        altar = self.move(vestry, 0)
        self.assertEqual(altar.screen, Screen.COMBAT)
        self.assertFalse(altar.room.exits)
        altar = self.step(DamageCommand(self.hero, self.enemy, DamageType.Pure, 100))
        self.assertEqual(altar.room.name, "Desecrated Altar")
        self.assertEqual([e.destination for e in altar.room.exits], ["Sacristy", "Main Hall"])
        self.assertEqual(len(altar.room.landmarks), 4)
        self.assertEqual(len(altar.room.edges), 4)
        hall = self.move(altar, 1)
        self.assertEqual([e.destination for e in hall.room.exits],
                         ["Desecrated Altar", "Sacristy", "Entrance"])
        self.assertEqual(len(entrance.room.landmarks), 1)
        self.assertIs(self.step().room, hall.room)
        self.assertEqual(self.move(hall, 2).room.name, "Entrance")

    def test_auto_fight_and_return_to_cleared_altar(self):
        hall = self.move(self.enter(), 0)
        self.assertFalse(self.starts)
        move = MoveCommand(self.hero, hall.room.revision, 0)
        fight = self.step(move, move)
        self.assertEqual(fight.screen, Screen.COMBAT)
        self.assertEqual(fight.room.name, "Desecrated Altar")
        self.assertFalse(fight.actions)
        self.assertEqual(len(self.starts), 1)
        self.assertEqual(len(self.attacks), 2)
        self.assertEqual(self.world.build_snapshot().duel_time, 0)
        self.world.get_component(self.hero, Souls).amount = 10
        after = self.step(MoveCommand(self.hero, fight.room.revision, 1),
                          NavigateCommand(self.hero, Action.LEAVE_CHAPEL),
                          NavigateCommand(self.hero, Action.OPEN_PERKS),
                          LearnPerkCommand(self.hero, "quick"),
                          StartDuelCommand(self.hero))
        self.assertEqual(after.screen, Screen.COMBAT)
        self.assertEqual(after.souls, 10)
        self.assertEqual(self.world.now(), 1 / 60)
        for _ in range(1200):
            self.world.update(1 / 60)
        won = self.world.build_snapshot().navigation
        self.assertEqual(won.screen, Screen.EXPLORE)
        self.assertEqual(won.room.name, "Desecrated Altar")
        self.assertEqual(len(won.room.exits), 2)
        self.assertEqual(won.souls, 20)
        again = self.move(self.move(won, 1), 0)
        self.assertEqual(again.screen, Screen.EXPLORE)
        self.assertEqual(again.souls, 20)
        self.assertEqual((len(self.starts), len(self.ends)), (1, 1))

    def test_simultaneous_lethal_hits_preserve_build_and_cancel_pending_attacks(self):
        self.world.get_component(self.hero, Souls).amount = 6
        hall = self.move(self.enter(), 0)
        attack, = [a for a in self.world.components[CastTime]
                   if self.world.get_component(a, Owner).unit_id == self.hero]
        self.world.get_component(attack, CastTime).value = 1
        self.move(hall, 0)
        draw = self.step(DamageCommand(self.hero, self.enemy, DamageType.Pure, 100),
                         DamageCommand(self.enemy, self.hero, DamageType.Pure, 100))
        self.assertEqual(draw.screen, Screen.MAP)
        self.assertEqual(draw.souls, 6)
        self.assertTrue(draw.has_perk)
        self.assertFalse(self.world.query_by_tag(Autocast))
        self.world.get_component(attack, CastTime).value = 0
        entrance = self.step(NavigateCommand(self.hero, Action.ENTER_CHAPEL))
        self.move(self.move(entrance, 0), 0)
        self.assertEqual(len(self.attacks), 3)
        for _ in range(70):
            self.world.update(1 / 60)
        self.assertEqual(len(self.attacks), 3)

    def test_defeat_clears_paid_upgrade_and_allows_a_fresh_choice(self):
        self.world.get_component(self.hero, Souls).amount = 17
        entrance = self.step(NavigateCommand(self.hero, Action.OPEN_PERKS),
                             LearnPerkCommand(self.hero, "bloodlust"),
                             LearnPerkCommand(self.hero, "heavy"),
                             NavigateCommand(self.hero, Action.CLOSE_PERKS),
                             NavigateCommand(self.hero, Action.ENTER_CHAPEL))
        damage = self.world.get_component(self.hero, AttackDamage)
        self.assertEqual(damage.effective_value, 150)
        self.move(self.move(entrance, 0), 0)
        lost = self.step(DamageCommand(self.enemy, self.hero, DamageType.Pure, 100))
        self.assertEqual(lost.screen, Screen.MAP)
        self.assertFalse(lost.has_perk)
        self.assertEqual(lost.souls, 0)
        self.assertEqual(damage.effective_value, 100)
        self.assertFalse(self.world.components[Perk])
        self.assertFalse(self.world.components[ModifierData])
        self.assertFalse(self.world.query_by_tag(Autocast))
        next_visit = self.step(NavigateCommand(self.hero, Action.OPEN_PERKS),
                               LearnPerkCommand(self.hero, "vampirism"),
                               NavigateCommand(self.hero, Action.CLOSE_PERKS),
                               NavigateCommand(self.hero, Action.ENTER_CHAPEL))
        next_fight = self.move(self.move(next_visit, 0), 0)
        self.assertEqual(next_fight.screen, Screen.COMBAT)
        self.assertEqual(set(self.world.get_component(self.hero, LearnedPerks).by_key), {"vampirism"})
        self.assertEqual(len(self.starts), 2)
        self.assertEqual(len(self.attacks), 4)
