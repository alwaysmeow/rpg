from game.component.ability import Owner
from game.component.behaviour import Behaviour
from game.component.target import Target
from game.core.command import DamageCommand
from game.core.damage_type import DamageType


class InstantDamageBehaviour(Behaviour):
    def __init__(self, amount: float, damage_type: DamageType):
        self.amount = amount
        self.damage_type = damage_type

    def on_cast_end(self, world, ability_id):
        caster_id = world.get_component(ability_id, Owner).unit_id
        target_id = world.get_component(caster_id, Target).unit_id
        world.schedule(DamageCommand(caster_id, target_id, self.damage_type, self.amount))
