import random
import unittest

from game.component.ability import Cooldown
from game.component.stats import Health
from game.component.target import Target
from game.core.command import (
    CombatEndCommand, DeathCommand, ManualCastCommand, SwitchTargetCommand, ToggleAutocastCommand,
)
from game.core.event import AutocastChangedEvent, DamageEvent, ResourceRestoreEvent
from game.system.combat import CombatSystem
from game.tag.tag import Autocast, Player
from game.world import GameWorld


class AutocastTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        world = self.world = GameWorld()
        self.hero, self.first, self.second = [world.create_entity() for _ in range(3)]
        world.add_tag(self.hero, Player)
        for unit in (self.hero, self.first, self.second):
            world.add_component(unit, Health(100))
        self.fireball = world.god.create_fireball(self.hero)
        self.heal = world.god.create_heal(self.hero)
        self.combat = world.get_system(CombatSystem)
        self.combat_id = self.combat.create_combat([[self.hero], [self.first, self.second]])
        self.encounter = self.combat.active_encounter(self.hero)
        self.target = world.get_component(self.hero, Target)
        self.hits, self.restores, self.changes = [], [], []
        self.combat.subscribe(DamageEvent, self.hits.append)
        self.combat.subscribe(ResourceRestoreEvent, self.restores.append)
        self.combat.subscribe(AutocastChangedEvent, self.changes.append)
        self.step()

    def step(self, *commands):
        for command in commands:
            self.world.inputs.put(command)
        self.world.update(1 / 60)

    def toggle(self, ability):
        return ToggleAutocastCommand(self.hero, ability, self.encounter)

    def test_enable_both_then_disable_one_on_its_ready_step(self):
        self.assertFalse(self.world.query_by_tag(Autocast))
        self.step(self.toggle(self.heal), self.toggle(self.fireball))
        self.assertEqual((len(self.hits), len(self.restores)), (1, 1))
        for _ in range(239):
            self.step()
        self.step(self.toggle(self.fireball))
        for _ in range(120):
            self.step()
        self.assertEqual([e.resource[Health] for e in self.restores], [0, 0])
        self.assertEqual(len(self.hits), 1)
        self.assertEqual(self.world.query_by_tag(Autocast), {self.heal})
        self.assertEqual([(e.ability_id, e.enabled) for e in self.changes],
                         [(self.heal, True), (self.fireball, True), (self.fireball, False)])

    def test_wait_for_target_on_enable_and_after_recharge(self):
        self.target.unit_id = None
        self.step(self.toggle(self.fireball))
        self.assertFalse(self.hits)
        self.assertEqual(self.world.get_component(self.fireball, Cooldown).value, 1)
        self.step(SwitchTargetCommand(self.hero, self.first, self.encounter))
        self.assertEqual([e.target_id for e in self.hits], [self.first])
        self.world.get_component(self.hero, Target).unit_id = None
        for _ in range(240):
            self.step()
        self.assertEqual(len(self.hits), 1)
        self.step(DeathCommand(self.first, self.hero))
        self.assertEqual([e.target_id for e in self.hits], [self.first, self.second])

    def test_manual_input_and_automatic_request_share_readiness(self):
        manual = ManualCastCommand(self.hero, self.heal, self.encounter)
        self.step(self.toggle(self.heal), manual)
        self.assertEqual(len(self.restores), 1)
        for _ in range(359):
            self.step()
        # Disable before the queued autocast runs. The manual cast must still land.
        self.step(manual, self.toggle(self.heal))
        self.assertEqual(len(self.restores), 2)
        self.assertFalse(self.world.has_tag(self.heal, Autocast))

    def test_cancel_queued_cast_and_reject_invalid_toggles(self):
        other = self.world.god.create_heal(self.first)
        attack = self.world.god.create_autoattack(self.hero)
        self.step(self.toggle(self.heal), self.toggle(self.heal),
                  self.toggle(other), self.toggle(attack), self.toggle(9999))
        self.assertFalse(self.restores)
        self.assertEqual([e.enabled for e in self.changes], [True, False])
        self.step(CombatEndCommand(self.combat_id))
        self.step(self.toggle(self.heal))
        self.combat.restart_combat(self.combat_id)
        self.step(self.toggle(self.heal))
        self.assertFalse(self.world.has_tag(self.heal, Autocast))
        self.assertFalse(self.restores)
