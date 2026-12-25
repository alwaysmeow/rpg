from dataclasses import dataclass


@dataclass
class Souls:
    amount: int = 0


@dataclass
class SoulReward:
    amount: int
    claimed: bool = False
