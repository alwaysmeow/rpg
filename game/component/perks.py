from dataclasses import dataclass, field


@dataclass
class LearnedPerks:
    by_key: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Perk:
    key: str
    ability_id: int | None = None
