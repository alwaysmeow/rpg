import random
import unittest

from game.component.ability import Cooldown, Owner
from game.component.behaviour import Behaviour
from game.component.stats import AttackDamage, Health
from game.component.target import Target
from game.core.command import CombatEndCommand, ManualCastCommand, SwitchTargetCommand
from game.core.event import AttackEvent, CastEndEvent, CastEvent
from game.system.combat import CombatSystem
from game.tag.tag import Dead, Player, TargetAbility
from game.world import GameWorld


class RecordCast(Behaviour):
    def __init__(self):
        self.effects = []

    def on_cast_end(self, world, ability_id):
        owner = world.get_component(ability_id, Owner).unit_id
        target = world.get_component(owner, Target)
        self.effects.append(target.unit_id if world.has_tag(ability_id, TargetAbility) else owner)


class ManualAbilityTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        world = self.world = GameWorld()
        self.hero, self.first, self.second = [world.create_entity() for _ in range(3)]
        world.add_tag(self.hero, Player)
        world.add_component(self.hero, AttackDamage(5))
        for enemy in (self.first, self.second):
            world.add_component(enemy, Health(100))
        self.combat = world.get_system(CombatSystem)
        self.combat_id = self.combat.create_combat([[self.hero], [self.first, self.second]])
        self.encounter = self.combat.active_encounter(self.hero)
        self.targeted = RecordCast()
        self.free = RecordCast()
        self.spell = world.god.create_ability(self.hero, [self.targeted], 0, 1, False)
        world.add_tag(self.spell, TargetAbility)
        self.self_cast = world.god.create_ability(self.hero, [self.free], 0, 1, False)
        self.casts, self.ends, self.attacks = [], [], []
        self.combat.subscribe(CastEvent, self.casts.append)
        self.combat.subscribe(CastEndEvent, self.ends.append)
        self.combat.subscribe(AttackEvent, self.attacks.append)

    def cast(self, ability):
        return ManualCastCommand(self.hero, ability, self.encounter)

    def step(self, *commands):
        for command in commands:
            self.world.inputs.put(command)
        self.world.update(1 / 60)

    def test_switch_redirects_next_autoattack_and_spell(self):
        attack = self.world.god.create_autoattack(self.hero)
        self.step()
        old = self.attacks[0].target_id
        new, = {self.first, self.second} - {old}
        self.world.get_component(attack, Cooldown).effective_regen = 60
        self.step(SwitchTargetCommand(self.hero, new, self.encounter), self.cast(self.spell))
        self.assertEqual([e.target_id for e in self.attacks], [old, new])
        self.assertEqual(self.world.get_component(new, Health).value, 95)
        self.assertEqual(self.targeted.effects, [new])
        self.assertEqual([e.target_id for e in self.ends], [new])

    def test_invalid_targets_do_not_consume_readiness_or_block_untargeted_spell(self):
        outsider = self.world.create_entity()
        self.combat.create_combat([[outsider], [self.world.create_entity()]])
        self.world.add_tag(self.first, Dead)
        for target in (self.hero, self.first, outsider, 9999, None):
            self.world.add_component(self.hero, Target(target))
            self.step(self.cast(self.spell))
        self.world.components[Target].pop(self.hero)
        self.step(self.cast(self.spell), self.cast(self.self_cast))
        self.assertEqual(self.targeted.effects, [])
        self.assertEqual(self.free.effects, [0])
        self.assertEqual([e.target_id for e in self.casts], [None])
        self.assertEqual(self.world.get_component(self.spell, Cooldown).value, 1)

    def test_invalid_player_commands_leave_target_and_abilities_unchanged(self):
        other = self.world.god.create_ability(self.first, [self.free], 0, 1, False)
        self.step()
        before = self.world.get_component(self.hero, Target).unit_id
        self.step(SwitchTargetCommand(self.hero, self.hero, self.encounter),
                  self.cast(other), self.cast(9999),
                  ManualCastCommand(self.first, other, self.encounter))
        self.assertEqual(self.world.get_component(self.hero, Target).unit_id, before)
        self.world.add_tag(self.hero, Dead)
        self.step(self.cast(self.self_cast))
        self.assertEqual(self.casts, [])
        self.assertEqual(self.free.effects, [])

    def test_repeated_input_is_not_buffered(self):
        self.step()
        request = self.cast(self.self_cast)
        self.step(request, request, request)
        for _ in range(59):
            self.step(request)
        self.step()
        self.assertEqual(self.free.effects, [self.hero])
        self.assertEqual(len(self.casts), 1)
        self.step(request)
        self.assertEqual(self.free.effects, [self.hero, self.hero])

    def test_pending_input_and_completion_do_not_cross_combat_end_or_rematch(self):
        delayed = self.world.god.create_ability(self.hero, [self.free], 0.1, 1, False)
        self.step()
        self.step(self.cast(delayed))
        self.assertEqual([e.ability_id for e in self.casts], [delayed])
        self.world.schedule(self.cast(self.self_cast), 0.1)
        self.step(CombatEndCommand(self.combat_id))
        self.step(self.cast(self.self_cast))
        self.combat.restart_combat(self.combat_id)
        for _ in range(10):
            self.step()
        self.assertEqual(self.ends, [])
        self.assertEqual(self.free.effects, [])
        self.encounter = self.combat.active_encounter(self.hero)
        self.step(self.cast(self.self_cast))
        self.assertEqual(self.free.effects, [self.hero])
