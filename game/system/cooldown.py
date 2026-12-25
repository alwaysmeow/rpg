from engine.system.system import System

from game.component.ability import Cooldown

from game.core.command import *
from game.core.event import CooldownUnsetEvent, CooldownSetEvent, CastEndEvent, AttackEvent

from utils import load_config

class CooldownSystem(System):
    def __init__(self, world, game_config_path="config/game.json"):
        super().__init__(world)

        config = load_config(game_config_path)
        self.attack_speed_coefficient = config["attack_speed_coefficient"]
    
    def cooldown_set(self, ability_id):
        cooldown = self.world.get_component(ability_id, Cooldown)
        if cooldown:
            cooldown.value = 0
        return CooldownSetEvent(ability_id)

    def cooldown_unset(self, ability_id):
        return CooldownUnsetEvent(ability_id)

    def update(self, delta):
        for ability_id, cooldown in self.world.components[Cooldown].items():
            before = cooldown.value
            rate = cooldown.effective_regen
            cooldown.value += rate * delta
            if before < 1 <= cooldown.value:
                # Keep the original queue position relative to damage and other
                # abilities. Only the event reports when the meter reached one.
                elapsed = min(delta, (1 - before) / rate)
                command = CooldownUnsetCommand(ability_id)
                command._event_time = self.world.now() + elapsed
                self.schedule(command)
