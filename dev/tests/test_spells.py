import random
import unittest

from game.behaviour.abilities.instant_damage import InstantDamageBehaviour
from game.component.ability import Cooldown
from game.component.stats import AttackDamage, Health, MagicResistance
from game.component.target import Target
from game.core.command import ManualCastCommand, SwitchTargetCommand
from game.core.damage_type import DamageType
from game.core.event import AttackEvent, CastEvent, CooldownUnsetEvent, DamageEvent, ResourceRestoreEvent
from game.system.combat import CombatSystem
from game.tag.tag import Player, TargetAbility
from game.world import GameWorld


class SpellTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(42)
        world = self.world = GameWorld()
        self.hero, self.first, self.second = [world.create_entity() for _ in range(3)]
        world.add_tag(self.hero, Player)
        world.add_component(self.hero, AttackDamage(1))
        for unit in (self.hero, self.first, self.second):
            world.add_component(unit, Health(100))
        self.health = world.get_component(self.hero, Health)
        combat = world.get_system(CombatSystem)
        combat.create_combat([[self.hero], [self.first, self.second]])
        self.encounter = combat.active_encounter(self.hero)
        self.damage, self.restores, self.casts, self.ready, self.attacks = [], [], [], [], []
        combat.subscribe(DamageEvent, self.damage.append)
        combat.subscribe(ResourceRestoreEvent, self.restores.append)
        combat.subscribe(CastEvent, self.casts.append)
        combat.subscribe(CooldownUnsetEvent, self.ready.append)
        combat.subscribe(AttackEvent, self.attacks.append)

    def step(self, *abilities):
        for ability in abilities:
            self.world.inputs.put(ManualCastCommand(self.hero, ability, self.encounter))
        self.world.update(1 / 60)

    def test_instant_damage_uses_configured_amount_and_type(self):
        ability = self.world.god.create_ability(
            self.hero, [InstantDamageBehaviour(amount=17, damage_type=DamageType.Pure)],
            cast_time=0, cooldown_duration=1, autocast=False
        )
        self.world.add_tag(ability, TargetAbility)
        self.step(ability)
        hit, = self.damage
        self.assertEqual((hit.damage_type, hit.amount), (DamageType.Pure, 17))

    def test_fireball_uses_current_enemy_and_magic_resistance(self):
        fireball = self.world.god.create_fireball(self.hero)
        self.step()
        initial = self.world.get_component(self.hero, Target).unit_id
        enemy, = {self.first, self.second} - {initial}
        self.world.add_component(enemy, MagicResistance(0.4))
        self.world.inputs.put(SwitchTargetCommand(self.hero, enemy, self.encounter))
        self.step(fireball)
        hit, = self.damage
        self.assertEqual((hit.source_id, hit.target_id, hit.damage_type, hit.amount),
                         (self.hero, enemy, DamageType.Magic, 18))
        self.assertEqual(self.world.get_component(initial, Health).value, 100)
        self.assertEqual(self.world.get_component(enemy, Health).value, 82)

    def test_heal_needs_no_target_and_reports_actual_restoration(self):
        heal = self.world.god.create_heal(self.hero)
        self.step()
        self.world.get_component(self.hero, Target).unit_id = None
        self.health.value = 70
        self.step(heal)
        self.assertEqual(self.health.value, 90)
        for _ in range(359):
            self.step()
        self.step(heal)
        self.assertEqual(self.health.value, 100)
        self.assertEqual([(e.entity_id, e.resource[Health]) for e in self.restores],
                         [(self.hero, 20), (self.hero, 10)])

    def test_independent_readiness_and_uninterrupted_attacks(self):
        attack = self.world.god.create_autoattack(self.hero)
        fireball = self.world.god.create_fireball(self.hero)
        heal = self.world.god.create_heal(self.hero)
        self.step()
        self.assertEqual([e.ability_id for e in self.casts], [attack])
        self.step(fireball, heal)
        self.assertEqual([e.amount for e in self.damage if e.damage_type == DamageType.Magic], [30])
        self.assertEqual(self.restores[0].resource, {Health: 0})
        for tick in range(1, 361):
            if tick in (239, 240, 359, 360):
                self.step(fireball, heal)
            else:
                self.step()
            if tick in (239, 359):
                ability = fireball if tick == 239 else heal
                self.assertLess(self.world.get_component(ability, Cooldown).value, 1)
        self.assertEqual([e.ability_id for e in self.casts if e.ability_id != attack],
                         [fireball, heal, fireball, heal])
        self.assertEqual([e.ability_id for e in self.ready if e.ability_id != attack],
                         [fireball, heal])
        for spell, seconds in ((fireball, 4), (heal, 6)):
            first, second = [e.time for e in self.casts if e.ability_id == spell]
            self.assertAlmostEqual(second - first, seconds)
        self.assertEqual([round(e.time * 60) for e in self.attacks], list(range(1, 362, 60)))
