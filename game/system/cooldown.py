from engine.system.system import System

from game.component.ability import Cooldown
from game.tag.tag import Attack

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
            cooldown.pending = False
            cooldown.value = 0
        return CooldownSetEvent(ability_id)

    def cooldown_unset(self, ability_id):
        return CooldownUnsetEvent(ability_id)

    def update(self, delta):
        for ability_id, cooldown in self.world.components[Cooldown].items():
            before = cooldown.value
            rate = cooldown.effective_regen
            cooldown.value += rate * delta
            # Accumulating 240 or 360 fixed steps can leave a spell a few
            # ulps short of ready. Preserve the existing attack step timing.
            if (rate > 0 and 1 - 1e-12 <= cooldown.value < 1
                    and not self.world.has_tag(ability_id, Attack)):
                cooldown.value = 1
            if before < 1 <= cooldown.value:
                # Keep the original queue position relative to damage and other
                # abilities. Only the event reports when the meter reached one.
                elapsed = min(delta, (1 - before) / rate)
                command = CooldownUnsetCommand(ability_id)
                command._event_time = self.world.now() + elapsed
                self.schedule(command)
