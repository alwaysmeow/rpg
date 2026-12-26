# Active abilities and autocast

These rules support manual control (BR-003) and autonomous builds (BR-060) in the [vision](../vision.md).

- **BR-088** Players can activate abilities directly from an action bar at the bottom of the combat view during a fight. Abilities granted by perks (BR-009) and equipment (BR-013) use the same controls and casting rules.
- **BR-089** Each combatant has a single current target shared by auto-attacks and all targeted abilities. After a target switch, the next auto-attack and the next targeted cast use the new target. Untargeted abilities require no selected target.
- **BR-090** Players can enable or disable autocast for individual active abilities. During combat, autocast uses an ability as soon as its normal casting requirements are met, without evaluating whether the effect would be useful. For example, an available heal casts even at full health. A targeted ability still requires a valid current target.

## Prototype scope

Perks grant active abilities in the first playable version. Test scenarios may grant abilities directly to combatants. Equipment integration is deferred.
