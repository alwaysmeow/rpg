# Combat and stats

[All findings and duel setup](README.md)

## BUG-01

**Unit 0 keeps attacking after death.**

1. Set `random.seed(1)`. Replace the standard duel with three units built from `templates/units/flaneur.json`. Call `world.god.create_autoattack` immediately after creating each unit. This gives the units IDs 0, 2 and 4.
2. Start combat with `CombatSystem.create_combat([[0, 2], [4]])`. After 30 steps, queue `DamageCommand(4, 0, DamageType.Pure, 100)`.
3. Advance another 110 steps and compare death and damage events. Repeat with unit 2 as the victim.

**Observed.** Unit 0 died at 0.517 s and dealt 4 damage at 2.033 s. Unit 2 never attacked after death. In a duel, clearing targets at the end of combat hides the bug.

**Cause.** [AbilitySystem._is_cast_possible](../../game/system/ability.py) tests the truth value of `caster_id`. The valid ID 0 evaluates to false, bypassing the `Dead` tag check.

**Acceptance criteria.** In both runs, the dead unit starts no new autoattacks while its ally continues fighting.

## BUG-02

**A single death triggers multiple DeathEvent instances.**

**Fixed.** Damage now schedules death only when a living target drops from positive HP to zero. The three-unit scenario produced one death for unit 2. [Regression tests](../../dev/tests/test_bug_02.py) cover simultaneous hits from different sources and repeated damage over time.

Repeat BUG-01 with unit 2 as the victim. Queue `DamageCommand(4, 2, DamageType.Pure, 100)` twice before advancing to the next step.

**Observed.** Two `DeathEvent` instances fired for unit 2 at 0.517 s. Hitting a target already at zero HP also triggers death processing.

**Cause.** [DamageSystem._process_damage](../../game/system/damage.py) checked only remaining HP after each hit. The second hit can land before the pending death command sets the `Dead` tag.

**Acceptance criteria.** Each transition from alive to dead emits exactly one death event. Test both simultaneous hits and subsequent damage over time.

## BUG-03

**Combat state, autoattacks and logging after a duel ends.**

**Fixed.** In the standard duel with and without a logger, combat ended once with `active=False` and `winner=1` (team index). Both cooldowns expired without new casts or errors. A separate targeted cast without a target was safely rejected without a logger. See the [regression tests](../../dev/tests/test_bug_03.py).

Run the README example. Inspect `CombatState` using the combat ID from `CombatEndEvent`. Repeat without assigning `world.logger`.

| Observation | Relevant code | Acceptance criteria |
| --- | --- | --- |
| Meowmeow won at 10.05 s, but the state still showed `active=True` and `winner=None` | [CombatSystem.combat_end](../../game/system/combat.py) | The state reflects the end event and combat outcome |
| The log reported missing targets at 10.10 and 15.067 s | [AbilitySystem._on_cooldown_unset](../../game/system/ability.py) | Cooldowns expiring after combat do not trigger new autoattacks for that encounter |
| Without a logger, calling `None.error` raised `AttributeError` at 10.10 s | [GameWorld](../../game/world.py), [AbilitySystem._is_cast_possible](../../game/system/ability.py) | A world using the default logger setting handles invalid casts without raising an exception |

Test the last case separately by requesting a targeted ability without a target. Stopping autoattacks can mask the logging failure.

## BUG-04

**Health regeneration uses a stale maximum HP value.**

**Fixed.** Both duel participants start at 1 HP/s with 100 max HP. [Regression tests](../../dev/tests/test_bug_04.py) cover initialization and changes in both directions as strength increases and decreases.

Start the duel. After the first step, check `Health.effective_max_value` and `Health.effective_regen` for both units.

**Observed.** With 100 max HP and zero strength, [HealthRegenFormula](../../game/core/formula.py) yields 1 HP/s. The simulation produced 0. Explicitly recalculating with `StatRef(Health, "effective_max_value")` restored the rate to 1.

**Cause.** [StatsSystem.update_stats](../../game/system/stats/stats.py) previously resolved dependencies only from requested fields. It now includes all fields recalculated in the current round, including the effective maximum.

**Acceptance criteria.** Regeneration starts at 1 HP/s without manual recalculation and updates whenever maximum HP changes.
