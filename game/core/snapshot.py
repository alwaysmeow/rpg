from dataclasses import dataclass

from engine.core.snapshot import BaseSnapshot


@dataclass(frozen=True)
class PerkNode:
    key: str
    name: str
    description: str
    parents: tuple[str, ...]
    status: str
    available: bool
    learned: bool


@dataclass
class Snapshot(BaseSnapshot):
    player_id: int | None = None
    perks: tuple[int, tuple[PerkNode, ...]] | None = None
    duel_time: float | None = None
