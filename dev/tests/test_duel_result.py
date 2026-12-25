import unittest

from app import GameApp
from game.core.command import DeathCommand, LearnPerkCommand, StartDuelCommand
from ui.hud.result import result_title


class DuelResultTests(unittest.TestCase):
    def setUp(self):
        self.app = GameApp()
        self.world = self.app.world
        self.hero = self.world.build_snapshot().player_id
        self.app.renderer.submit(LearnPerkCommand(self.hero, "bloodlust"))
        self.app.renderer.submit(StartDuelCommand(self.hero))
        self.world.update(1 / 60)
        self.first, self.second = sorted(
            eid for eid, data in self.world.build_snapshot().entities.items()
            if "CombatParticipation" in data
        )

    def test_first_team_wins(self):
        self.assertIsNone(result_title(self.world.build_snapshot()))
        self.world.schedule(DeathCommand(self.second, self.first))
        self.world.update(1 / 60)
        self.assertEqual(result_title(self.world.build_snapshot()), "flaneur wins!")

    def test_simultaneous_deaths(self):
        self.world.schedule(DeathCommand(self.first, self.second))
        self.world.schedule(DeathCommand(self.second, self.first))
        self.world.update(1 / 60)
        self.assertEqual(result_title(self.world.build_snapshot()), "Draw")

    def test_restart_preserves_world_and_replaces_finished_snapshot(self):
        self.world.schedule(DeathCommand(self.first, self.second))
        self.world.update(1 / 60)
        finished = self.world.build_snapshot()
        self.assertEqual(result_title(finished), "meowmeow wins!")
        self.assertEqual(finished.perks[0], 10)
        entities = self.world.entities.copy()
        self.app.renderer.submit(StartDuelCommand(self.hero))
        self.world.update(1 / 60)
        current = self.world.build_snapshot()
        self.assertIs(self.app.world, self.world)
        self.assertEqual(self.world.entities, entities)
        self.assertIsNone(result_title(current))
        self.assertIsNone(current.perks)
        self.assertEqual(current.duel_time, 0)
        self.assertEqual(result_title(finished), "meowmeow wins!")
