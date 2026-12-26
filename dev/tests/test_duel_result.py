import unittest

from dev.test_scripts import test_script as prepare_duel
from game.world import GameWorld
from game.core.command import DeathCommand, LearnPerkCommand, StartDuelCommand
from ui.hud.result import result_title


class DuelResultTests(unittest.TestCase):
    def setUp(self):
        self.world = GameWorld()
        self.hero = prepare_duel(self.world, prepare=True)
        self.world.inputs.put(LearnPerkCommand(self.hero, "bloodlust"))
        self.world.inputs.put(StartDuelCommand(self.hero))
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
        self.world.inputs.put(StartDuelCommand(self.hero))
        self.world.update(1 / 60)
        current = self.world.build_snapshot()
        self.assertEqual(current.player_id, self.hero)
        self.assertEqual(self.world.entities, entities)
        self.assertIsNone(result_title(current))
        self.assertIsNone(current.perks)
        self.assertEqual(current.duel_time, 0)
        self.assertEqual(result_title(finished), "meowmeow wins!")
