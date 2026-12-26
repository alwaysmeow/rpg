import json
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from engine.core.event import NoneEvent
from engine.system.system import System
from game.behaviour.abilities.life_steal import LifeSteal
from game.behaviour.abilities.resource_restore import ResourceRestoreBehaviour
from game.component.ability import Owner
from game.component.behaviour import CompositeBehaviour
from game.component.combat import CombatParticipation, CombatState
from game.component.modifier import SourceModifiers, TargetModifiers
from game.component.navigation import Journey, Screen
from game.component.perks import LearnedPerks, Perk
from game.component.souls import Souls
from game.core.snapshot import PerkNode
from game.component.stats import AttackDamage, AttackSpeed, Health
from game.core.command import StatsUpdateCommand
from game.core.event import AttackEvent, DamageEvent, PerkLearnedEvent
from game.core.modifier_type import ModifierType
from game.core.statref import StatRef
from game.system.stats.stats import StatsSystem


@dataclass(frozen=True)
class PerkDefinition:
    name: str
    description: str
    cost: int
    effects: Mapping[str, float]
    start: bool = False
    requires_any: tuple[str, ...] = ()
    excludes: tuple[str, ...] = ()
    ability: str | None = None


@dataclass(frozen=True)
class _Availability:
    learned: frozenset[str]
    result: tuple[int, tuple[PerkNode, ...]]


class PerkSystem(System):
    def __init__(self, world, path="templates/perks.json"):
        super().__init__(world)
        self.subscribe(AttackEvent, self._on_attack)
        self.subscribe(DamageEvent, self._on_damage)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        definitions = {}
        for key, spec in data.items():
            for field in ("requires_any", "excludes"):
                spec[field] = tuple(spec.get(field, ()))
            spec["effects"] = MappingProxyType(spec["effects"])
            definitions[key] = PerkDefinition(**spec)
        self.perks = MappingProxyType(definitions)
        self._availability: dict[int, _Availability] = {}
        self._exclusions = {key: set() for key in self.perks}
        for key, perk in self.perks.items():
            links = set(perk.requires_any) | set(perk.excludes)
            if key in links or links - self.perks.keys() or perk.cost < 0:
                raise ValueError(f"Invalid perk: {key}")
            if perk.ability not in (None, "fireball", "heal"):
                raise ValueError(f"Unknown ability for perk: {key}")
            if perk.start and (perk.cost or perk.requires_any):
                raise ValueError(f"Invalid starting perk: {key}")
            for other in perk.excludes:
                self._exclusions[key].add(other)
                self._exclusions[other].add(key)

    def _blocked(self, learned, souls, key):
        perk = self.perks[key]
        if key in learned:
            return "Learned"
        if not learned.keys().isdisjoint(self._exclusions[key]):
            return "Excluded"
        if perk.start and learned:
            return "Start only"
        if not perk.start and learned.keys().isdisjoint(perk.requires_any):
            return "Locked"
        if souls < perk.cost:
            return f"Need {perk.cost} souls"
        return None

    def snapshot(self, unit_id):
        learned = self.world.get_component(unit_id, LearnedPerks).by_key
        souls = self.world.get_component(unit_id, Souls).amount
        # Match the inputs to _blocked, including changes made outside this system.
        cached = self._availability.get(unit_id)
        if cached and cached.result[0] == souls and cached.learned == learned.keys():
            return cached.result

        nodes = []
        for key, perk in self.perks.items():
            blocked = self._blocked(learned, souls, key)
            price = "Free" if not perk.cost else f"{perk.cost} souls"
            nodes.append(PerkNode(key, perk.name, perk.description, perk.requires_any,
                                  blocked or price, blocked is None, key in learned))
        result = souls, tuple(nodes)
        self._availability[unit_id] = _Availability(frozenset(learned), result)
        return result

    def learn(self, unit_id, key):
        journey = self.world.get_component(unit_id, Journey)
        if journey and journey.screen is not Screen.PERKS:
            return NoneEvent()
        learned = self.world.get_component(unit_id, LearnedPerks)
        souls = self.world.get_component(unit_id, Souls)
        member = self.world.get_component(unit_id, CombatParticipation)
        if member and self.world.get_component(member.combat_id, CombatState).active:
            return NoneEvent()
        if not learned or not souls or key not in self.perks:
            return NoneEvent()
        if self._blocked(learned.by_key, souls.amount, key):
            return NoneEvent()

        definition = self.perks[key]
        perk_id = self.world.create_entity()
        ability_id = None
        if definition.ability == "fireball":
            ability_id = self.world.god.create_fireball(unit_id)
        elif definition.ability == "heal":
            ability_id = self.world.god.create_heal(unit_id)
        self.world.add_component(perk_id, Perk(key, ability_id))
        self.world.add_component(perk_id, Owner(unit_id))
        learned.by_key[key] = perk_id
        souls.amount -= definition.cost
        self._grant_effects(unit_id, perk_id, definition.effects)
        return PerkLearnedEvent(unit_id, perk_id, key)

    def clear_build(self, unit_id):
        """Remove only entities and stat bonuses owned by the player's perks."""
        learned = self.world.get_component(unit_id, LearnedPerks).by_key
        target = self.world.get_component(unit_id, TargetModifiers)
        retired = set(learned.values())
        changed = set()
        for perk_id in learned.values():
            ability_id = self.world.get_component(perk_id, Perk).ability_id
            if ability_id is not None:
                retired.add(ability_id)
            source = self.world.get_component(perk_id, SourceModifiers)
            if source:
                for stat, modifiers in source.map.items():
                    for modifier in modifiers:
                        target.map[stat].remove(modifier)
                        retired.add(modifier)
                    changed.add(StatRef(stat, "effective_value"))
        learned.clear()
        self._availability.pop(unit_id, None)
        for components in self.world.components.values():
            for entity in retired:
                components.pop(entity, None)
        for entities in self.world.tags.values():
            entities.difference_update(retired)
        self.world.entities.difference_update(retired)
        if changed:
            self.schedule(StatsUpdateCommand(unit_id, changed))

    def _grant_effects(self, unit_id, perk_id, effects):
        behaviours = []
        if "heal_on_attack" in effects:
            behaviours.append(ResourceRestoreBehaviour({Health: effects["heal_on_attack"]}))
        if "life_steal" in effects:
            behaviours.append(LifeSteal(effects["life_steal"]))
        if behaviours:
            self.world.add_component(perk_id, CompositeBehaviour(*behaviours))

        modifiers = self.world.get_system(StatsSystem).modifiers
        for key, stat in (("attack_damage", AttackDamage), ("attack_speed", AttackSpeed)):
            if key in effects:
                modifier = modifiers.create_modifier(stat, effects[key], ModifierType.Multiplier)
                self.world.get_or_create_component(perk_id, SourceModifiers).map[stat].append(modifier)
                self.world.get_or_create_component(unit_id, TargetModifiers).map[stat].append(modifier)
                self.schedule(StatsUpdateCommand(unit_id, {StatRef(stat, "effective_value")}))

    def _behaviours(self, unit_id):
        learned = self.world.get_component(unit_id, LearnedPerks)
        if learned:
            for perk_id in learned.by_key.values():
                behaviour = self.world.get_component(perk_id, CompositeBehaviour)
                if behaviour:
                    yield perk_id, behaviour

    def _on_attack(self, event):
        for perk_id, behaviour in self._behaviours(event.attacker_id):
            behaviour.on_attack(self.world, perk_id)

    def _on_damage(self, event):
        for perk_id, behaviour in self._behaviours(event.source_id):
            behaviour.on_damage_dealt(self.world, perk_id, event)
