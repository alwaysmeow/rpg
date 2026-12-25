from game.component.ability import Owner
from game.component.behaviour import Behaviour
from game.component.stats import Health
from game.core.command import ResourceRestoreCommand
from game.tag.tag import Dead


class LifeSteal(Behaviour):
    def __init__(self, fraction):
        self.fraction = fraction

    def on_damage_dealt(self, world, perk_id, event):
        owner = world.get_component(perk_id, Owner).unit_id
        amount = int(event.amount * self.fraction)
        if amount > 0 and not world.has_tag(owner, Dead) and world.get_component(owner, Health).value > 0:
            world.schedule(ResourceRestoreCommand(owner, {Health: amount}))
