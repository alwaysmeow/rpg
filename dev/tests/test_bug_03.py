import unittest

from game.component.ability import Owner
from game.component.combat import CombatState
from game.component.target import Target
from game.core.command import CastCommand, DeathCommand
from game.core.event import CombatEndEvent
from game.system.ability import AbilitySystem
from game.system.combat import CombatSystem
from game.tag.tag import Autocast, Dead
from game.world import GameWorld


class Bug03Tests(unittest.TestCase):
    def test_combat_end_records_winner_and_stops_autocast(self):
        world = GameWorld()
        first = world.create_entity()
        second = world.create_entity()
        first_attack = world.god.create_autoattack(first)
        world.god.create_autoattack(second)
        combat_id = world.get_system(CombatSystem).create_combat([[first], [second]])
        end_events = []
        world.get_system(CombatSystem).subscribe(CombatEndEvent, end_events.append)

        world.schedule(DeathCommand(second, first))
        world.update(1 / 60)

        state = world.get_component(combat_id, CombatState)
        self.assertFalse(state.active)
        self.assertEqual(state.winner, 0)
        self.assertEqual(len(end_events), 1)
        self.assertFalse(world.has_tag(first_attack, Autocast))
        self.assertIsNone(world.get_component(first, Target).unit_id)

        # A cooldown event after combat cannot restart the autoattack.
        world.get_system(AbilitySystem)._autocast_trigger(first_attack)
        world.update(1 / 60)
        self.assertIsNone(world.get_component(first, Target).unit_id)

    def test_invalid_target_cast_is_safe_without_logger(self):
        world = GameWorld()
        unit = world.create_entity()
        attack = world.god.create_autoattack(unit)
        world.add_component(unit, Target(None))

        world.schedule(CastCommand(attack))
        world.update(1 / 60)

    def test_living_team_wins_when_other_team_is_dead(self):
        world = GameWorld()
        first, ally, second = [world.create_entity() for _ in range(3)]
        world.god.create_autoattack(first)
        world.god.create_autoattack(ally)
        world.god.create_autoattack(second)
        combat_id = world.get_system(CombatSystem).create_combat([[first, ally], [second]])
        world.schedule(DeathCommand(second, first))
        world.update(1 / 60)
        self.assertEqual(world.get_component(combat_id, CombatState).winner, 0)


if __name__ == "__main__":
    unittest.main()
