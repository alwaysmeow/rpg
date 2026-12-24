import unittest
from unittest.mock import patch

from app import GameApp
from game.core.command import DeathCommand
from ui.hud.result import result_title


class DuelResultTests(unittest.TestCase):
    def setUp(self):
        self.app = GameApp()
        self.world = self.app.world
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

    def test_restart_replaces_finished_world_and_snapshot(self):
        self.world.schedule(DeathCommand(self.first, self.second))
        self.app._start_duel()
        self.app._thread.join(timeout=2)
        self.assertFalse(self.app._thread.is_alive())
        self.assertEqual(result_title(self.app.bridge.latest_snapshot()), "meowmeow wins!")

        with patch.object(self.app, "_start_duel"):
            self.app._restart()
        self.assertIsNot(self.app.world, self.world)
        self.assertIsNone(self.app.bridge.latest_snapshot())
        self.assertEqual(self.app.world.now(), 0)
        self.app.world.update(1 / 60)
        self.assertIsNone(result_title(self.app.world.build_snapshot()))
