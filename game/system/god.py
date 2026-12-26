from engine.system.time import TimeSystem
from engine.system.event.event import EventSystem

from game.component.stats import Health
from game.component.ability import Owner, Cooldown, CastTime, Spell
from game.component.behaviour import CompositeBehaviour
from game.component.effect import EffectTarget, EffectDuration, Effects
from game.tag.tag import Ability, Attack, TargetAbility, Autocast

from game.core.command import *
from game.core.damage_type import DamageType
from game.core.formula import AttackDelayFormula

from game.behaviour.abilities.attack import AttackBehaviour
from game.behaviour.abilities.instant_damage import InstantDamageBehaviour
from game.behaviour.abilities.resource_restore import ResourceRestoreBehaviour
from game.behaviour.effects.damage_over_time import DamageOverTimeBehaviour

class God:
    def __init__(self, world):
        self.world = world
    
    def create_ability(self, owner, behaviours, cast_time, cooldown_duration, autocast):
        ability_id = self.world.create_entity()

        self.world.add_component(ability_id, CompositeBehaviour(*behaviours))
        self.world.add_component(ability_id, Owner(owner))
        self.world.add_component(ability_id, CastTime(cast_time))
        # Readiness is measured on a normalized meter from zero to one.
        cooldown = Cooldown(1, 1 / cooldown_duration) if cooldown_duration else Cooldown(0, 1)
        self.world.add_component(ability_id, cooldown)

        self.world.add_tag(ability_id, Ability)
        if autocast:
            self.world.add_tag(ability_id, Autocast)

        return ability_id
    
    def create_fireball(self, owner_id):
        damage = InstantDamageBehaviour(amount=30, damage_type=DamageType.Magic)
        ability_id = self.create_ability(
            owner_id, [damage], cast_time=0, cooldown_duration=4, autocast=False
        )
        self.world.add_tag(ability_id, TargetAbility)
        description = f"Deal {damage.amount} {damage.damage_type.value.lower()} damage to your target."
        self.world.add_component(ability_id, Spell("fireball", description))
        return ability_id

    def create_heal(self, owner_id):
        ability_id = self.create_ability(
            owner_id, [ResourceRestoreBehaviour({Health: 20})],
            cast_time=0, cooldown_duration=6, autocast=False
        )
        self.world.add_component(ability_id, Spell("heal", "Restore up to 20 HP to yourself."))
        return ability_id

    def create_autoattack(self, owner_id):
        ability_id = self.create_ability(
            owner_id, 
            [
                AttackBehaviour(),
            ], 
            0, 1, True
        )
        self.world.add_tag(ability_id, Attack)
        self.world.add_tag(ability_id, TargetAbility)
        return ability_id
    
    def create_dot_effect(self, target_id, damage, delay):
        effect_id = self.world.create_entity()

        self.world.add_component(effect_id, EffectTarget(target_id))
        self.world.add_component(effect_id, EffectDuration(None))
        self.world.add_component(effect_id, CompositeBehaviour(
            DamageOverTimeBehaviour(DamageType.Pure, damage, delay)
        ))

        effects = self.world.get_or_create_component(target_id, Effects)
        effects.set.add(effect_id)

        self.exec_cmd(EffectApplyCommand(effect_id))

    def exec_cmd(self, command):
        self.world.get_system(EventSystem).scheduler.schedule(
            self.world.get_system(TimeSystem).now,
            command
        )
