from engine.system.system import System

from game.component.behaviour import CompositeBehaviour
from game.component.effect import DURATION_EPSILON, EffectDuration, Effects, EffectTarget
from game.core.command import EffectRemoveCommand, EffectTickCommand
from game.core.event import EffectApplyEvent, EffectTickEvent, EffectRemoveEvent


class _ExpireEffectCommand(EffectRemoveCommand):
    # At the same timestamp, let the last tick and its damage run first.
    priority = EffectTickCommand.priority - 1

    def unique_key(self):
        return (_ExpireEffectCommand, self.effect_id)


class EffectSystem(System):
    def create_effect(self):
        pass

    def apply(self, effect_id):
        target = self.world.get_component(effect_id, EffectTarget)
        if target:
            self.world.get_or_create_component(target.entity_id, Effects).add(effect_id)
        self._invoke(effect_id, "on_apply")
        return EffectApplyEvent(effect_id)

    def tick(self, effect_id):
        self._invoke(effect_id, "on_tick")
        return EffectTickEvent(effect_id)

    def remove(self, effect_id):
        duration = self.world.get_component(effect_id, EffectDuration)
        if duration:
            duration.next_tick = None
        self.cancel_unique_command((_ExpireEffectCommand, effect_id))
        self._invoke(effect_id, "on_remove")
        effects = self._target_effects(effect_id)
        if effects:
            effects.discard(effect_id)
        return EffectRemoveEvent(effect_id)

    def _target_effects(self, effect_id):
        target = self.world.get_component(effect_id, EffectTarget)
        if target:
            return self.world.get_component(target.entity_id, Effects)

    def _invoke(self, effect_id, method_name):
        behaviour = self.world.get_component(effect_id, CompositeBehaviour)
        if behaviour:
            getattr(behaviour, method_name)(self.world, effect_id)

    def effect_still_active(self, effect_id):
        duration_component = self.world.get_component(effect_id, EffectDuration)
        if duration_component:
            return duration_component.remaining is None or duration_component.remaining > 0
        return False

    def update(self, delta):
        for effect_id, duration in self.world.components[EffectDuration].items():
            if duration.remaining is None:
                continue
            effects = self._target_effects(effect_id)
            if not effects or effect_id not in effects.set:
                continue

            duration.remaining -= delta
            if abs(duration.remaining) <= DURATION_EPSILON:
                duration.remaining = 0

            # Keep scheduled timestamps even when the step crosses both deadlines.
            step_end = self.world.now() + delta
            cutoff = step_end + min(0, duration.remaining)
            if duration.next_tick is not None and duration.next_tick <= cutoff + DURATION_EPSILON:
                self.schedule_at(EffectTickCommand(effect_id), min(duration.next_tick, cutoff))
            if duration.remaining <= 0:
                self.schedule_at(_ExpireEffectCommand(effect_id), cutoff)
