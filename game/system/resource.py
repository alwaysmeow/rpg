from engine.system.system import System

from game.component.navigation import Journey
from game.component.souls import Souls, SoulReward
from game.component.stats import Health, Mana, Stamina
from game.core.event import DeathEvent, UseResourceEvent, ResourceRestoreEvent

class ResourceSystem(System):
    def __init__(self, world):
        super().__init__(world)
        self.subscribe(DeathEvent, self._reward_kill)
        self.regenerable = [
            Health,
            Mana,
            Stamina
        ]
    
    def update(self, delta):
        for meter_type in self.regenerable:
            self._update_meters(meter_type, delta)
    
    def resource_restore(self, entity_id, resource):
        result = {}

        for resource_type in resource:
            resource_component = self.world.get_component(entity_id, resource_type)
            if resource_component:
                old_value = resource_component.value
                resource_component.value += resource[resource_type]
                # Ratios can turn a whole heal into 9.999999999999993 HP.
                restored = resource_component.value - old_value
                result[resource_type] = int(round(restored, 10))
        
        return ResourceRestoreEvent(entity_id, result)

    def use_resource(self, entity_id, resource):
        result = {}

        for resource_type in resource:
            resource_component = self.world.get_component(entity_id, resource_type)
            if resource_component:
                old_value = resource_component.value
                resource_component.value -= resource[resource_type]
                result[resource_type] = old_value - resource_component.value
        
        return UseResourceEvent(entity_id, result)

    def _update_meters(self, meter_type, delta):
        for unit_id in self.world.components[meter_type]:
            meter = self.world.get_component(unit_id, meter_type)
            self._update_meter(meter, delta)

    def _update_meter(self, meter, delta):
        meter.value += meter.effective_regen * delta

    def _reward_kill(self, event):
        # Expedition rewards wait for the outcome of simultaneous lethal hits.
        if not self.world.has_component(event.killer_id, Journey):
            self.grant_kill_reward(event.killer_id, event.victim_id)

    def grant_kill_reward(self, killer, victim):
        reward = self.world.get_component(victim, SoulReward)
        souls = self.world.get_component(killer, Souls)
        if reward and souls and not reward.claimed and killer != victim:
            reward.claimed = True
            souls.amount += reward.amount
            return reward.amount
        return 0
