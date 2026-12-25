from game.component.behaviour import Behaviour
from game.component.effect import DURATION_EPSILON, EffectDuration, EffectTarget
from game.core.command import DamageCommand, EffectTickCommand

class DamageOverTimeBehaviour(Behaviour):
    def __init__(self, damage_type, damage_amount, delay):
        self.damage_type = damage_type
        self.damage_amount = damage_amount
        self.delay = delay

    def on_apply(self, world, effect_id):
        world.schedule(EffectTickCommand(effect_id))
    
    def on_tick(self, world, effect_id):
        duration = world.get_component(effect_id, EffectDuration)
        tick_time = world.now()
        if duration and duration.remaining is not None:
            if duration.next_tick is not None:
                tick_time = duration.next_tick
            cutoff = world.now() + min(0, duration.remaining)
            if tick_time > cutoff + DURATION_EPSILON:
                return
            tick_time = min(tick_time, cutoff)

        target = world.get_component(effect_id, EffectTarget)
        world.schedule_at(
            DamageCommand(effect_id, target.entity_id if target else None,
                          self.damage_type, self.damage_amount),
            tick_time,
        )

        if duration is None:
            return
        if duration.remaining is None:
            world.schedule(EffectTickCommand(effect_id), self.delay)
        else:
            # Anchor the next interval to the intended tick, not its processing step.
            duration.next_tick = tick_time + self.delay
            if self.delay > DURATION_EPSILON and duration.next_tick <= cutoff + DURATION_EPSILON:
                world.schedule_at(EffectTickCommand(effect_id), min(duration.next_tick, cutoff))

    def on_remove(self, world, effect_id):
        from game.system.effect import EffectSystem
        effect_system = world.get_system(EffectSystem)
        effect_system.cancel_unique_command((EffectTickCommand, effect_id))