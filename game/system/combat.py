from engine.system.system import System

from engine.core.event import NoneEvent
from game.tag.tag import Attack, Combat, Dead, Autocast, Player

from game.component.target import Target
from game.component.ability import Owner
from game.component.combat import CombatParticipation, CombatState
from game.component.effect import Effects

from game.core.command import *
from game.core.event import DeathEvent, TargetChangedEvent

class CombatSystem(System):
    def __init__(self, world):
        super().__init__(world)

        self.subscribe(DeathEvent, self._on_death)
    
    def create_combat(self, teams):
        combat_id = self.world.create_entity()

        self.world.add_component(combat_id, CombatState())

        for team_index in range(len(teams)):
            for unit_id in teams[team_index]:
                self.world.add_component(unit_id, CombatParticipation(combat_id, team_index))

        self.world.add_tag(combat_id, Combat)

        self._update_all_targets(combat_id)
        
        self.schedule(CombatStartCommand(combat_id))

        return combat_id
    
    def restart_combat(self, combat_id):
        previous = self.world.get_component(combat_id, CombatState)
        self.world.add_component(combat_id, CombatState(previous.revision + 1))
        self._update_all_targets(combat_id)
        return self.combat_start(combat_id)

    def combat_start(self, combat_id):
        teams = self._get_teams(combat_id)
        return CombatStartEvent(combat_id, teams)

    def combat_end(self, combat_id):
        teams = self._get_teams(combat_id)
        state = self.world.get_component(combat_id, CombatState)
        state.active = False
        state.winner = self._get_winner(teams)
        for key in state.pending_attacks:
            self.cancel_unique_command(key)
        state.pending_attacks.clear()
        self._stop_all_autoattacks(teams)
        self._unset_all_targets(combat_id)
        self._remove_all_effects(combat_id)
        return CombatEndEvent(combat_id, teams)

    def _get_winner(self, teams):
        for team_index, team in enumerate(teams):
            if any(not self.world.has_tag(unit_id, Dead) for unit_id in team):
                return team_index
        return None

    def _stop_all_autoattacks(self, teams):
        for team in teams:
            for unit_id in team:
                abilities = self.world.query_by_component(
                    Owner,
                    include_filters={"unit_id": [unit_id]},
                )
                for ability_id in abilities:
                    if self.world.has_tag(ability_id, Attack):
                        self.world.remove_tag(ability_id, Autocast)

    def active_encounter(self, unit_id):
        """A rematch reuses the combat entity but replaces its state."""
        member = self.world.get_component(unit_id, CombatParticipation)
        if member and not self.world.has_tag(unit_id, Dead):
            state = self.world.get_component(member.combat_id, CombatState)
            if state and state.active:
                return member.combat_id, state.revision
        return None

    def valid_enemy(self, unit_id, target_id):
        member = self.world.get_component(unit_id, CombatParticipation)
        enemy = self.world.get_component(target_id, CombatParticipation)
        return (member is not None and enemy is not None
                and member.combat_id == enemy.combat_id
                and member.team_index != enemy.team_index
                and not self.world.has_tag(target_id, Dead))

    def switch_target(self, unit_id, target_id, encounter):
        if (not self.world.has_tag(unit_id, Player)
                or encounter is None or self.active_encounter(unit_id) != encounter
                or not self.valid_enemy(unit_id, target_id)):
            return NoneEvent()
        self.world.add_component(unit_id, Target(target_id))
        return TargetChangedEvent(unit_id, target_id)

    def _find_new_target(self, enemies):
        for enemy_id in enemies:
            if not self.world.has_tag(enemy_id, Dead):
                return enemy_id
        return None
    
    def _update_targets_after_death(self, victim_participation: CombatParticipation):
        teams = self._get_teams(victim_participation.combat_id)

        for team_index in range(len(teams)):
            if team_index != victim_participation.team_index:
                enemies = self._get_enemies(teams, team_index)
                new_target_id = self._find_new_target(enemies)
                for unit_id in teams[team_index]:
                    if not self.world.has_tag(unit_id, Dead):
                        self.world.add_component(unit_id, Target(new_target_id))
    
    def _update_all_targets(self, combat_id):
        teams = self._get_teams(combat_id)

        for team_index in range(len(teams)):
            enemies = self._get_enemies(teams, team_index)
            new_target_id = self._find_new_target(enemies)
            for unit_id in teams[team_index]:
                if not self.world.has_tag(unit_id, Dead):
                    self.world.add_component(unit_id, Target(new_target_id))

    def _unset_all_targets(self, combat_id):
        teams = self._get_teams(combat_id)

        for team_index in range(len(teams)):
            for unit_id in teams[team_index]:
                self.world.get_or_create_component(unit_id, Target).unit_id = None
    
    def _remove_all_effects(self, combat_id):
        teams = self._get_teams(combat_id)

        for team_index in range(len(teams)):
            for unit_id in teams[team_index]:
                # TODO: remove unit's effects event
                effects = self.world.get_or_create_component(unit_id, Effects).set
                for effect_id in effects:
                    self.schedule(EffectRemoveCommand(effect_id))

    def _get_teams(self, combat_id):
        # TODO: maybe create component for teams
        units_id = self.world.query_by_component(
            CombatParticipation,
            include_filters = {
                "combat_id": [combat_id],
            },
        )

        teams = []

        for unit_id in units_id:
            participation = self.world.get_component(unit_id, CombatParticipation)
            while participation.team_index >= len(teams):
                teams.append([])
            teams[participation.team_index].append(unit_id)
        
        return teams

    def _get_participants(self, combat_id):
        return self.world.query_by_component(
            CombatParticipation,
            include_filters = {
                "combat_id": [combat_id],
            },
        )

    def _get_enemies(self, teams, team_index):
        return [enemy for i, team in enumerate(teams) if i != team_index for enemy in team]
    
    def _check_combat_end(self, combat_id):
        units_id = self._get_participants(combat_id)

        teams_alive = set()

        for unit_id in units_id:
            participation = self.world.get_component(unit_id, CombatParticipation)
            if not self.world.has_tag(unit_id, Dead):
                teams_alive.add(participation.team_index)
            if len(teams_alive) > 1:
                return False

        self.schedule(CombatEndCommand(combat_id))

        return True

    def _on_death(self, event: DeathEvent):
        victim_participation = self.world.get_component(event.victim_id, CombatParticipation)
        if victim_participation:
            self._update_targets_after_death(victim_participation)
            self._check_combat_end(victim_participation.combat_id)