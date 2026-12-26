from game.component.combat import Duel
from game.component.navigation import Journey
from game.component.perks import LearnedPerks
from game.component.souls import Souls, SoulReward
from game.system.combat import CombatSystem
from game.tag.tag import Player


def test_script(world, *, prepare=False):
    flaneur = world.unit_builder.build_from_file("templates/units/flaneur.json")
    world.god.create_autoattack(flaneur)
    meowmeow = world.unit_builder.build_from_file("templates/units/meowmeow.json")
    world.god.create_autoattack(meowmeow)

    if prepare:
        world.add_tag(meowmeow, Player)
        world.add_component(meowmeow, LearnedPerks())
        world.add_component(meowmeow, Souls())
        world.add_component(meowmeow, Duel(flaneur))
        world.add_component(flaneur, SoulReward(10))
    else:
        world.get_system(CombatSystem).create_combat([[flaneur], [meowmeow]])
    return meowmeow


def expedition(world):
    hero = test_script(world, prepare=True)
    world.add_component(hero, Journey())
    return hero
