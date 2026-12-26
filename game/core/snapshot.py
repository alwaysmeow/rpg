from dataclasses import dataclass

from engine.core.snapshot import BaseSnapshot
from game.component.navigation import Action, Screen


@dataclass(frozen=True)
class Landmark:
    name: str
    x: float
    y: float
    current: bool


@dataclass(frozen=True)
class ExitView:
    label: str
    destination: str | None


@dataclass(frozen=True)
class RoomView:
    location: str
    name: str
    description: str
    revision: int
    exits: tuple[ExitView, ...]
    landmarks: tuple[Landmark, ...]
    edges: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class NavigationView:
    screen: Screen
    actions: tuple[Action, ...]
    souls: int
    has_perk: bool
    room: RoomView | None = None
    notice: str = ""


@dataclass(frozen=True)
class PerkNode:
    key: str
    name: str
    description: str
    parents: tuple[str, ...]
    status: str
    available: bool
    learned: bool


@dataclass(frozen=True)
class SpellView:
    ability_id: int
    key: str
    description: str
    available: bool
    remaining: float
    progress: float
    autocast: bool


@dataclass
class Snapshot(BaseSnapshot):
    player_id: int | None = None
    perks: tuple[int, tuple[PerkNode, ...]] | None = None
    duel_time: float | None = None
    navigation: NavigationView | None = None
    encounter: tuple[int, int] | None = None
    spells: tuple[SpellView, ...] = ()
