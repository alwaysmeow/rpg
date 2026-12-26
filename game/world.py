from queue import SimpleQueue

from engine.system.event.event import EventSystem
from game.system.duel import DuelSystem
from game.system.navigation import NavigationSystem
from game.system.perks import PerkSystem
from engine.world import World

from game.system.combat import CombatSystem
from game.system.damage import DamageSystem
from game.system.cooldown import CooldownSystem
from game.system.ability import AbilitySystem
from game.system.resource import ResourceSystem
from game.system.stats.stats import StatsSystem
from game.system.attack_speed import AttackSpeedSystem
from game.system.effect import EffectSystem
from game.system.god import God

from game.builder.unit import UnitBuilder
from game.builder.snapshot import SnapshotBuilder

class GameWorld(World):
    def __init__(self, game_config_path="config/game.json", logger=None):
        super().__init__()

        self.registry_system(CombatSystem(self))
        self.registry_system(DamageSystem(self, game_config_path))
        self.registry_system(CooldownSystem(self, game_config_path))
        self.registry_system(AbilitySystem(self))
        self.registry_system(ResourceSystem(self))
        self.registry_system(StatsSystem(self))
        self.registry_system(AttackSpeedSystem(self))
        self.registry_system(EffectSystem(self))

        self.inputs = SimpleQueue()
        self.registry_system(PerkSystem(self))
        self.registry_system(DuelSystem(self))
        self.registry_system(NavigationSystem(self))

        self.unit_builder = UnitBuilder(self)

        # Temporary object
        self.god = God(self)

        self.logger = logger

    def update(self, delta):
        while not self.inputs.empty():
            self.schedule(self.inputs.get_nowait())

        # Outside encounters, process requests without advancing combat time.
        if self.get_system(DuelSystem).awaiting_input():
            self.get_system(EventSystem).process(self.now())
            return

        self.get_system(CooldownSystem).update(delta)
        self.get_system(ResourceSystem).update(delta)
        self.get_system(EffectSystem).update(delta)
        super().update(delta)

    def build_snapshot(self):
        return SnapshotBuilder.build(self)