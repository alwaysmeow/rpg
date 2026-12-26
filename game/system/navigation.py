import json
from pathlib import Path

from engine.core.event import NoneEvent
from engine.system.system import System
from game.component.combat import CombatParticipation, CombatState, Duel
from game.component.navigation import Action, Journey, Screen
from game.component.perks import LearnedPerks
from game.component.souls import Souls
from game.core.command import StartDuelCommand
from game.core.event import CombatEndEvent, NavigationEvent
from game.system.perks import PerkSystem
from game.system.resource import ResourceSystem
from game.core.snapshot import ExitView, Landmark, NavigationView, RoomView


class NavigationSystem(System):
    def __init__(self, world, path="templates/chapel.json"):
        super().__init__(world)
        location = json.loads(Path(path).read_text(encoding="utf-8"))
        self.name = location["name"]
        self.rooms = location["rooms"]
        self.entrance = location["entrance"]
        self._views: dict[int, RoomView] = {}
        self.subscribe(CombatEndEvent, self._on_combat_end)
        if self.entrance not in self.rooms:
            raise ValueError("Missing entrance")
        for key, room in self.rooms.items():
            for route in room["exits"]:
                if route["to"] not in self.rooms:
                    raise ValueError(f"Unknown destination from {key}")

    def _actions(self, journey, has_perk):
        if journey.screen is Screen.MAP:
            if has_perk:
                return Action.OPEN_PERKS, Action.ENTER_CHAPEL
            return (Action.OPEN_PERKS,)
        if journey.screen is Screen.PERKS:
            return (Action.CLOSE_PERKS,)
        if journey.screen is Screen.EXPLORE and journey.room == self.entrance:
            return (Action.LEAVE_CHAPEL,)
        return ()

    def navigate(self, hero, action):
        journey = self.world.get_component(hero, Journey)
        if not journey:
            return NoneEvent()
        has_perk = bool(self.world.get_component(hero, LearnedPerks).by_key)
        if action not in self._actions(journey, has_perk):
            return NoneEvent()
        journey.notice = ""
        if action is Action.OPEN_PERKS:
            journey.screen = Screen.PERKS
        elif action is Action.ENTER_CHAPEL:
            return self._arrive(hero, journey, self.entrance)
        else:
            self._return_to_map(hero, journey)
        return NavigationEvent(hero, journey.screen)

    def move(self, hero, revision, index):
        journey = self.world.get_component(hero, Journey)
        if not journey or journey.screen is not Screen.EXPLORE or revision != journey.revision:
            return NoneEvent()
        routes = self.rooms[journey.room]["exits"]
        if not isinstance(index, int) or not 0 <= index < len(routes):
            return NoneEvent()
        return self._arrive(hero, journey, routes[index]["to"])

    def _arrive(self, hero, journey, key):
        journey.screen = Screen.EXPLORE
        journey.room = key
        journey.visited.add(key)
        journey.revision += 1
        journey.notice = ""
        self._views.pop(hero, None)
        if self.rooms[key].get("encounter") and key not in journey.cleared:
            journey.screen = Screen.COMBAT
            self.schedule(StartDuelCommand(hero))
        return NavigationEvent(hero, journey.screen)

    def _return_to_map(self, hero, journey):
        journey.screen = Screen.MAP
        journey.room = None
        journey.visited.clear()
        journey.cleared.clear()
        self._views.pop(hero, None)

    def _on_combat_end(self, event):
        for hero, journey in self.world.components[Journey].items():
            duel = self.world.get_component(hero, Duel)
            if journey.screen is not Screen.COMBAT or duel.combat_id != event.combat_id:
                continue
            winner = self.world.get_component(event.combat_id, CombatState).winner
            team = self.world.get_component(hero, CombatParticipation).team_index
            journey.revision += 1
            self._views.pop(hero, None)
            if winner == team:
                amount = self.world.get_system(ResourceSystem).grant_kill_reward(hero, duel.opponent_id)
                journey.cleared.add(journey.room)
                journey.screen = Screen.EXPLORE
                journey.notice = f"Victory  +{amount} souls"
            else:
                self._return_to_map(hero, journey)
                if winner is None:
                    journey.notice = "Draw. You keep your perks and souls."
                else:
                    self.world.get_system(PerkSystem).clear_build(hero)
                    self.world.get_component(hero, Souls).amount = 0
                    journey.notice = "Defeat. Choose a starting perk to begin again."

    def _room_view(self, journey):
        current = self.rooms[journey.room]
        # Only known rooms receive indices in the visible graph.
        known = [key for key in self.rooms if key in journey.visited]
        indices = {key: i for i, key in enumerate(known)}
        landmarks = tuple(
            Landmark(self.rooms[key]["name"], *self.rooms[key]["position"], key == journey.room)
            for key in known
        )
        edges = set()
        for key, index in indices.items():
            for route in self.rooms[key]["exits"]:
                if route["to"] in indices:
                    edges.add(tuple(sorted((index, indices[route["to"]]))))
        exits = tuple(
            ExitView(route["label"], self.rooms[route["to"]]["name"]
                     if route["to"] in journey.visited else None)
            for route in current["exits"] if journey.screen is Screen.EXPLORE
        )
        return RoomView(self.name, current["name"], current["description"],
                        journey.revision, exits, landmarks, tuple(sorted(edges)))

    def snapshot(self, hero, journey):
        has_perk = bool(self.world.get_component(hero, LearnedPerks).by_key)
        if journey.room is not None and hero not in self._views:
            self._views[hero] = self._room_view(journey)
        return NavigationView(
            journey.screen, self._actions(journey, has_perk),
            self.world.get_component(hero, Souls).amount, has_perk, self._views.get(hero),
            journey.notice,
        )
