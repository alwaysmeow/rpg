import unittest

from app import GameApp
from engine.system.event.event import EventSystem
from game.component.combat import CombatState
from game.component.navigation import Action, Screen
from game.component.perks import LearnedPerks
from game.component.souls import Souls
from game.core.command import LearnPerkCommand, NavigateCommand, StartDuelCommand
from game.core.event import NavigationEvent


class MapTests(unittest.TestCase):
    def setUp(self):
        self.app = GameApp()
        self.world = self.app.world
        self.hero = self.world.build_snapshot().player_id
        self.events = []
        self.world.get_system(EventSystem).bus.subscribe(NavigationEvent, self.events.append)

    def step(self, *commands):
        for command in commands:
            self.app.renderer.submit(command)
        self.world.update(1 / 60)
        return self.world.build_snapshot()

    def test_return_and_reopen_with_the_same_build(self):
        self.world.get_component(self.hero, Souls).amount = 13
        initial = self.step()
        self.assertEqual(initial.navigation.screen, Screen.MAP)
        self.assertIn(Action.OPEN_PERKS, initial.navigation.actions)
        self.assertIsNone(initial.perks)
        tree = self.step(NavigateCommand(self.hero, Action.OPEN_PERKS))
        self.assertEqual(tree.navigation.screen, Screen.PERKS)
        self.assertIn(Action.CLOSE_PERKS, tree.navigation.actions)
        learned = self.step(LearnPerkCommand(self.hero, "bloodlust"))
        back = self.step(NavigateCommand(self.hero, Action.CLOSE_PERKS))
        self.assertTrue(back.navigation.has_perk)
        self.assertFalse(initial.navigation.has_perk)
        self.assertEqual(back.navigation.souls, 13)
        self.assertIsNone(back.perks)
        reopened = self.step(NavigateCommand(self.hero, Action.OPEN_PERKS))
        self.assertIs(reopened.perks, learned.perks)
        self.assertEqual(reopened.perks[0], 13)
        self.assertEqual([n.key for n in reopened.perks[1] if n.learned], ["bloodlust"])
        self.assertIs(self.app.world, self.world)
        self.assertFalse(self.world.components[CombatState])
        self.assertEqual(self.world.now(), 0)

    def test_invalid_requests_do_not_bypass_the_map(self):
        self.world.get_component(self.hero, Souls).amount = 10
        self.step(NavigateCommand(0, Action.OPEN_PERKS),
                  NavigateCommand(self.hero, Action.CLOSE_PERKS),
                  LearnPerkCommand(self.hero, "vampirism"))
        self.assertFalse(self.events)
        self.step(NavigateCommand(self.hero, Action.OPEN_PERKS),
                  NavigateCommand(self.hero, Action.OPEN_PERKS),
                  LearnPerkCommand(self.hero, "bloodlust"),
                  StartDuelCommand(self.hero))
        self.assertEqual([e.screen for e in self.events], [Screen.PERKS])
        back = self.step(NavigateCommand(self.hero, Action.CLOSE_PERKS),
                         LearnPerkCommand(self.hero, "quick"),
                         StartDuelCommand(self.hero))
        self.assertEqual(back.navigation.souls, 10)
        self.assertEqual(set(self.world.get_component(self.hero, LearnedPerks).by_key), {"bloodlust"})
        self.assertFalse(self.world.components[CombatState])
        self.assertEqual(self.world.now(), 0)
