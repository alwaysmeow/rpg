from dataclasses import dataclass
from typing import Set, List

from engine.core.command import Command

from game.component.navigation import Action
from game.core.event import *

# execute(self, world) methods of commands should use local import for preventing circular dependencies

class AttackCommand(Command[AttackEvent]):
    priority = 5

    def __init__(self, ability_id: int):
        self.ability_id = ability_id

    def execute(self, world) -> AttackEvent:
        from game.system.ability import AbilitySystem
        return world.get_system(AbilitySystem).attack(self.ability_id)

class DelayedAttackCommand(AttackCommand):
    """Distinguish overlapping casts, even by the same ability."""

    def __init__(self, ability_id, combat_id):
        super().__init__(ability_id)
        self.combat_id = combat_id

    def unique_key(self):
        return self

    def execute(self, world):
        from game.component.combat import CombatState
        world.get_component(self.combat_id, CombatState).pending_attacks.discard(self)
        return super().execute(world)


@dataclass
class SwitchTargetCommand(Command[TargetChangedEvent]):
    priority = 5
    unit_id: int
    target_id: int
    encounter: tuple[int, int]

    def execute(self, world):
        from game.system.combat import CombatSystem
        return world.get_system(CombatSystem).switch_target(
            self.unit_id, self.target_id, self.encounter
        )


@dataclass
class ManualCastCommand(Command[CastEvent]):
    priority = 5
    unit_id: int
    ability_id: int
    encounter: tuple[int, int]

    def execute(self, world):
        from game.system.ability import AbilitySystem
        return world.get_system(AbilitySystem).manual_cast(
            self.unit_id, self.ability_id, self.encounter
        )


@dataclass
class ToggleAutocastCommand(Command[AutocastChangedEvent]):
    priority = 5
    unit_id: int
    ability_id: int
    encounter: tuple[int, int]

    def execute(self, world):
        from game.system.ability import AbilitySystem
        return world.get_system(AbilitySystem).toggle_autocast(
            self.unit_id, self.ability_id, self.encounter
        )


@dataclass
class CastCommand(Command[CastEvent]):
    priority = 5
    ability_id: int
    encounter: tuple[int, int] | None = None

    def execute(self, world):
        from game.system.ability import AbilitySystem
        return world.get_system(AbilitySystem).autocast(self.ability_id, self.encounter)


@dataclass
class CastEndCommand(Command[CastEndEvent]):
    priority = 5
    ability_id: int
    encounter: tuple[int, int]

    def execute(self, world):
        from game.system.ability import AbilitySystem
        return world.get_system(AbilitySystem).cast_end(self.ability_id, self.encounter)


class CombatStartCommand(Command[CombatStartEvent]):
    priority = 0

    def __init__(self, combat_id: int):
        self.combat_id = combat_id

    def execute(self, world) -> CombatStartEvent:
        from game.system.combat import CombatSystem
        return world.get_system(CombatSystem).combat_start(self.combat_id)

class CombatEndCommand(Command[CombatEndEvent]):
    priority = 0

    def __init__(self, combat_id: int):
        self.combat_id = combat_id

    def execute(self, world) -> CombatEndEvent:
        from game.system.combat import CombatSystem
        return world.get_system(CombatSystem).combat_end(self.combat_id)

    def unique_key(self):
        return (CombatEndCommand, self.combat_id)

class CooldownSetCommand(Command[CooldownSetEvent]):
    priority = 5

    def __init__(self, ability_id: int):
        self.ability_id = ability_id

    def execute(self, world) -> CooldownSetEvent:
        from game.system.cooldown import CooldownSystem
        return world.get_system(CooldownSystem).cooldown_set(self.ability_id)

class CooldownUnsetCommand(Command[CooldownUnsetEvent]):
    priority = 5

    def __init__(self, ability_id: int):
        self.ability_id = ability_id

    def execute(self, world) -> CooldownUnsetEvent:
        from game.system.cooldown import CooldownSystem
        return world.get_system(CooldownSystem).cooldown_unset(self.ability_id)

class DamageCommand(Command[DamageEvent]):
    priority = 5

    def __init__(self, source_id: int, target_id: int, damage_type, amount: float):
        self.source_id = source_id
        self.target_id = target_id
        self.damage_type = damage_type
        self.amount = amount

    def execute(self, world) -> DamageEvent:
        from game.system.damage import DamageSystem
        return world.get_system(DamageSystem).damage(self.source_id, self.target_id, self.damage_type, self.amount)

class DeathCommand(Command[DeathEvent]):
    priority = 5

    def __init__(self, victim_id: int, killer_id: int):
        self.victim_id = victim_id
        self.killer_id = killer_id

    def execute(self, world) -> DeathEvent:
        from game.system.damage import DamageSystem
        return world.get_system(DamageSystem).death(self.victim_id, self.killer_id)

class EffectApplyCommand(Command[EffectApplyEvent]):
    priority = 5

    def __init__(self, effect_id: int): # TODO: analyse behaviour
        self.effect_id = effect_id

    def execute(self, world) -> DeathEvent:
        from game.system.effect import EffectSystem
        return world.get_system(EffectSystem).apply(self.effect_id)

class EffectTickCommand(Command[EffectTickEvent]):
    priority = 5

    def __init__(self, effect_id: int):
        self.effect_id = effect_id

    def execute(self, world) -> DeathEvent:
        from game.system.effect import EffectSystem
        return world.get_system(EffectSystem).tick(self.effect_id)
    
    def unique_key(self):
        return (EffectTickCommand, self.effect_id)

class EffectRemoveCommand(Command[EffectRemoveEvent]):
    priority = 5

    def __init__(self, effect_id: int):
        self.effect_id = effect_id

    def execute(self, world) -> DeathEvent:
        from game.system.effect import EffectSystem
        return world.get_system(EffectSystem).remove(self.effect_id)

class StatsCreateCommand(Command[StatsCreateEvent]):
    priority = 15

    def __init__(self, entity_id: int, components: List):
        self.entity_id = entity_id
        self.components = components

    def execute(self, world) -> StatsCreateEvent:
        from game.system.stats.stats import StatsSystem
        return world.get_system(StatsSystem).create_stats(self.entity_id, self.components)

class StatsUpdateCommand(Command[StatsUpdateEvent]):
    priority = 10

    def __init__(self, entity_id: int, statrefs: Set):
        self.entity_id = entity_id
        self.statrefs = statrefs

    def execute(self, world) -> StatsUpdateEvent:
        from game.system.stats.stats import StatsSystem
        return world.get_system(StatsSystem).update_stats(self.entity_id, self.statrefs)

class ResourceRestoreCommand(Command[ResourceRestoreEvent]):
    priority = 10

    def __init__(self, entity_id: int, resource: Set):
        self.entity_id = entity_id
        self.resource = resource

    def execute(self, world) -> ResourceRestoreEvent:
        from game.system.resource import ResourceSystem
        return world.get_system(ResourceSystem).resource_restore(self.entity_id, self.resource)

class UseResourceCommand(Command[UseResourceEvent]):
    priority = 10

    def __init__(self, entity_id: int, resource: Set):
        self.entity_id = entity_id
        self.resource = resource

    def execute(self, world) -> UseResourceEvent:
        from game.system.resource import ResourceSystem
        return world.get_system(ResourceSystem).use_resource(self.entity_id, self.resource)

@dataclass
class LearnPerkCommand(Command[PerkLearnedEvent]):
    unit_id: int
    key: str

    def execute(self, world):
        from game.system.perks import PerkSystem
        return world.get_system(PerkSystem).learn(self.unit_id, self.key)


@dataclass
class StartDuelCommand(Command[CombatStartEvent]):
    unit_id: int

    def execute(self, world):
        from game.system.duel import DuelSystem
        return world.get_system(DuelSystem).start(self.unit_id)


@dataclass
class NavigateCommand(Command[NavigationEvent]):
    unit_id: int
    action: Action

    def execute(self, world):
        from game.system.navigation import NavigationSystem
        return world.get_system(NavigationSystem).navigate(self.unit_id, self.action)


@dataclass
class MoveCommand(Command[NavigationEvent]):
    unit_id: int
    revision: int
    exit_index: int

    def execute(self, world):
        from game.system.navigation import NavigationSystem
        return world.get_system(NavigationSystem).move(self.unit_id, self.revision, self.exit_index)
