from engine.system.system import System
from engine.core.event import NoneEvent

from game.component.ability import Owner, CastTime, Cooldown, ResourceCost
from game.component.combat import CombatParticipation, CombatState
from game.component.target import Target
from game.component.behaviour import CompositeBehaviour
from game.system.combat import CombatSystem
from game.tag.tag import Ability, Player, TargetAbility, Attack, Autocast

from game.core.command import *
from game.core.event import *

class AbilitySystem(System):
    def __init__(self, world):
        super().__init__(world)

        self.combat = world.get_system(CombatSystem)
        self.subscribe(CooldownUnsetEvent, self._on_cooldown_unset)
        self.subscribe(CombatStartEvent, self._on_combat_start)
        self.subscribe(TargetChangedEvent, self._on_target_changed)
        self.subscribe(DeathEvent, self._on_death)
    
    def attack(self, ability_id):
        attacker_id = self._get_caster_id(ability_id)
        target_id = self._get_target_id(attacker_id)
        if (self.combat.active_encounter(attacker_id) is None
                or not self.combat.valid_enemy(attacker_id, target_id)):
            return NoneEvent()
        self._invoke(ability_id, "on_attack")
        return AttackEvent(attacker_id, target_id, ability_id)

    def _player_spell(self, unit_id, ability_id):
        return (self.world.has_tag(unit_id, Player)
                and self._get_caster_id(ability_id) == unit_id
                and self.world.has_tag(ability_id, Ability)
                and not self.world.has_tag(ability_id, Attack))

    def manual_cast(self, unit_id, ability_id, encounter):
        if not self._player_spell(unit_id, ability_id):
            return NoneEvent()
        return self.cast(ability_id, encounter)

    def toggle_autocast(self, unit_id, ability_id, encounter):
        if (not self._player_spell(unit_id, ability_id)
                or encounter is None or self.combat.active_encounter(unit_id) != encounter):
            return NoneEvent()
        enabled = not self.world.has_tag(ability_id, Autocast)
        if enabled:
            self.world.add_tag(ability_id, Autocast)
            self._autocast_trigger(ability_id)
        else:
            self.world.remove_tag(ability_id, Autocast)
        return AutocastChangedEvent(unit_id, ability_id, enabled)

    def autocast(self, ability_id, encounter):
        # A toggle may have disabled this spell since the request was queued.
        if not self.world.has_tag(ability_id, Autocast):
            return NoneEvent()
        return self.cast(ability_id, encounter)

    def _valid_cast_context(self, ability_id, caster_id, encounter):
        if (encounter is None or self.combat.active_encounter(caster_id) != encounter
                or not self.world.has_tag(ability_id, Ability)):
            return False
        return (not self.world.has_tag(ability_id, TargetAbility)
                or self.combat.valid_enemy(caster_id, self._get_target_id(caster_id)))

    def can_cast(self, ability_id, encounter):
        caster_id = self._get_caster_id(ability_id)
        return (self._valid_cast_context(ability_id, caster_id, encounter)
                and self._is_ability_ready(ability_id)
                and self._enough_resources(ability_id))

    def cast(self, ability_id, encounter):
        if not self.can_cast(ability_id, encounter):
            return NoneEvent()

        caster_id = self._get_caster_id(ability_id)
        cooldown = self.world.get_component(ability_id, Cooldown)
        if cooldown:
            cooldown.pending = True
        target_id = self._cast_target(ability_id, caster_id)
        self._invoke(ability_id, "on_cast")
        delay = self._get_cast_time(ability_id)
        if self.world.has_tag(ability_id, Attack):
            if delay:
                combat_id, _ = encounter
                command = DelayedAttackCommand(ability_id, combat_id)
                state = self.world.get_component(combat_id, CombatState)
                state.pending_attacks.add(command.unique_key())
                self.schedule(command, delay)
            else:
                self.schedule(AttackCommand(ability_id))
        else:
            self.schedule(CastEndCommand(ability_id, encounter), delay)

        self.schedule(CooldownSetCommand(ability_id))
        return CastEvent(caster_id, target_id, ability_id)

    def cast_end(self, ability_id, encounter):
        caster_id = self._get_caster_id(ability_id)
        if not self._valid_cast_context(ability_id, caster_id, encounter):
            return NoneEvent()
        target_id = self._cast_target(ability_id, caster_id)
        self._invoke(ability_id, "on_cast_end")
        return CastEndEvent(caster_id, target_id, ability_id)

    def _cast_target(self, ability_id, caster_id):
        if self.world.has_tag(ability_id, TargetAbility):
            return self._get_target_id(caster_id)
        return None

    def _invoke(self, ability_id, method_name):
        behaviour = self.world.get_component(ability_id, CompositeBehaviour)
        if behaviour:
            getattr(behaviour, method_name)(self.world, ability_id)

    def _get_caster_id(self, ability_id):
        caster = self.world.get_component(ability_id, Owner)
        if caster:
            return caster.unit_id
        else:
            return None

    def _get_target_id(self, caster_id):
        target = self.world.get_component(caster_id, Target)
        if target:
            return target.unit_id
        else:
            return None

    def _get_cost(self, ability_id):
        cost = self.world.get_component(ability_id, ResourceCost)
        if cost:
            return cost.cost
        else:
            return {}

    def _get_cast_time(self, ability_id):
        cast_time_component = self.world.get_component(ability_id, CastTime)
        if cast_time_component:
            return cast_time_component.value
        else:
            return 0

    def _is_ability_ready(self, ability_id):
        cooldown = self.world.get_component(ability_id, Cooldown)
        return not cooldown or (not cooldown.pending and cooldown.value >= 1)
    
    def _enough_resources(self, ability_id):
        cost = self._get_cost(ability_id)
        caster_id = self._get_caster_id(ability_id)

        for resource_type in cost:
            resource_component = self.world.get_component(caster_id, resource_type)

            if not resource_component or resource_component.value < cost[resource_type]:
                return False

        return True

    def _autocast_trigger(self, ability_id):
        if self.world.has_tag(ability_id, Autocast):
            encounter = self.combat.active_encounter(self._get_caster_id(ability_id))
            if encounter is not None:
                self.schedule(CastCommand(ability_id, encounter))

    def _on_cooldown_unset(self, cooldown_event_result: CooldownEvent):
        self._autocast_trigger(cooldown_event_result.ability_id)
    
    def _on_combat_start(self, combat_start_event_result: CombatStartEvent):
        for team in combat_start_event_result.teams:
            for unit_id in team:
                abilities = self.world.query_by_component(
                    Owner,
                    include_filters = { "unit_id": [unit_id] }
                )
                
                for ability_id in abilities:
                    self._autocast_trigger(ability_id)

    def _on_target_changed(self, event: TargetChangedEvent):
        self._retry_targeted({event.unit_id})

    def _on_death(self, event: DeathEvent):
        # CombatSystem retargets the surviving combatants before this listener.
        member = self.world.get_component(event.victim_id, CombatParticipation)
        if member:
            self._retry_targeted(self.world.query_by_component(
                CombatParticipation, include_filters={"combat_id": [member.combat_id]}
            ))

    def _retry_targeted(self, unit_ids):
        for ability_id in self.world.query_by_tag(Autocast):
            if (self.world.has_tag(ability_id, TargetAbility)
                    and self._get_caster_id(ability_id) in unit_ids
                    and self._is_ability_ready(ability_id)):
                self._autocast_trigger(ability_id)
