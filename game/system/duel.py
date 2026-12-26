from engine.core.event import NoneEvent
from engine.system.system import System
from game.component.ability import Cooldown, Owner
from game.component.combat import CombatState, Duel
from game.component.navigation import Journey, Screen
from game.component.perks import LearnedPerks
from game.component.souls import SoulReward
from game.component.stats import Health
from game.system.combat import CombatSystem
from game.tag.tag import Attack, Autocast, Dead


class DuelSystem(System):
    """Run repeatable two-unit encounters with the same combatants."""

    def awaiting_input(self):
        duels = self.world.components[Duel]
        return bool(duels) and not any(self.active(duel) for duel in duels.values())

    def active(self, duel):
        return duel.combat_id is not None and self.world.get_component(
            duel.combat_id, CombatState
        ).active

    def start(self, hero):
        # A standalone duel request cannot bypass expedition navigation.
        journey = self.world.get_component(hero, Journey)
        if journey and journey.screen is not Screen.COMBAT:
            return NoneEvent()
        duel = self.world.get_component(hero, Duel)
        learned = self.world.get_component(hero, LearnedPerks)
        if not duel or self.active(duel) or not learned or not learned.by_key:
            return NoneEvent()

        combat = self.world.get_system(CombatSystem)
        duel.started_at = self.world.now()
        if duel.combat_id is None:
            duel.combat_id = combat.create_combat([[duel.opponent_id], [hero]])
            return NoneEvent()  # create_combat schedules CombatStartCommand.

        for unit in (hero, duel.opponent_id):
            self.world.remove_tag(unit, Dead)
            health = self.world.get_component(unit, Health)
            health.value = health.effective_max_value
            reward = self.world.get_component(unit, SoulReward)
            if reward:
                reward.claimed = False
            for ability in self.world.query_by_tag(Attack):
                if self.world.get_component(ability, Owner).unit_id == unit:
                    self.world.get_component(ability, Cooldown).value = 1
                    self.world.add_tag(ability, Autocast)

        return combat.restart_combat(duel.combat_id)
