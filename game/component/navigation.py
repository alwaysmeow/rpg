from dataclasses import dataclass, field
from enum import Enum, auto


class Screen(Enum):
    MAP = auto()
    PERKS = auto()
    EXPLORE = auto()
    COMBAT = auto()


class Action(Enum):
    OPEN_PERKS = auto()
    CLOSE_PERKS = auto()
    ENTER_CHAPEL = auto()
    LEAVE_CHAPEL = auto()


@dataclass
class Journey:
    screen: Screen = Screen.MAP
    room: str | None = None
    visited: set[str] = field(default_factory=set)
    revision: int = 0
    cleared: set[str] = field(default_factory=set)
    notice: str = ""
