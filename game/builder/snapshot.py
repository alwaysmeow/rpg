import json

from game.core.snapshot import Snapshot
from game.component.combat import Duel
from game.component.navigation import Journey, Screen
from game.system.navigation import NavigationSystem
from game.component.perks import LearnedPerks
from game.system.duel import DuelSystem
from game.system.perks import PerkSystem
from game.tag.tag import Player

def is_json_serializable(value):
    try:
        json.dumps(value)
        return True
    except (TypeError, OverflowError):
        return False

class SnapshotBuilder:
    def build(world):
        snapshot = Snapshot(world.now())

        # Outside combat the map and tree only need the player's compact view.
        for hero, journey in world.components[Journey].items():
            snapshot.player_id = hero
            snapshot.navigation = world.get_system(NavigationSystem).snapshot(hero, journey)
            if journey.screen is Screen.PERKS:
                snapshot.perks = world.get_system(PerkSystem).snapshot(hero)
            if journey.screen is not Screen.COMBAT:
                return snapshot

        entities = {}

        for entity_id in world.entities:
            entities[entity_id] = {}
            entities[entity_id]["Tags"] = []
        
        for tag_type in world.tags:
            tag_name = str(tag_type.__name__)
            for entity_id in world.tags[tag_type]:
                entities[entity_id]["Tags"].append(tag_name)

        for component_type in world.components:
            component_name = str(component_type.__name__)
            for entity_id in world.components[component_type]:
                component = world.components[component_type][entity_id]
                component_dict = component.__dict__

                snapshot_item = {}

                for key in component_dict:
                    value = component_dict[key]

                    # Behaviours, Formulas, Stats are not in snapshot
                    if is_json_serializable(value):
                        snapshot_item[key] = value.copy() if isinstance(value, dict) else value

                entities[entity_id][component_name] = snapshot_item

        snapshot.entities = entities

        for player in world.query_by_tag(Player):
            duel = world.get_component(player, Duel)
            if duel and world.has_component(player, LearnedPerks):
                snapshot.player_id = player
                snapshot.duel_time = world.now() - duel.started_at
                if not world.get_system(DuelSystem).active(duel):
                    snapshot.perks = world.get_system(PerkSystem).snapshot(player)
        return snapshot