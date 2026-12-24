# Effects and simulation time

[All findings](README.md)

For BUG-05 and BUG-06, create a single Flaneur without an autoattack, attach a logger and collect `DamageEvent` instances. Call `world.god.create_dot_effect(unit_id, 1, 1)`. Retrieve the only effect ID with `next(iter(world.components[EffectDuration]))`. Run each scenario for ten steps of 0.25 s each.

## BUG-05

**Reapplying an effect restores a cancelled command.**

After the first step, queue `EffectRemoveCommand` followed by `EffectApplyCommand` with the same effect ID.

| Source | Damage timestamps (s) |
| --- | --- |
| Initial application | 0.25 |
| Reapplication and subsequent ticks | 0.50 · 1.50 · 2.50 |
| Unexpected ticks from the initial application | 1.25 · 2.25 |

**Cause.** [CommandScheduler.schedule](../../engine/system/event/scheduler.py) clears the cancellation flag for the shared key. The old entry remains in the queue and becomes eligible to run again.

**Acceptance criteria.** Only the new sequence of ticks runs after reapplication. At the engine level, reusing a key must leave previously cancelled entries cancelled.

## BUG-06

**An effect deals damage after it expires.**

In a separate run, manually set `EffectDuration.remaining = 0.6` on the effect before the first step. The factory creates an indefinite effect by default. Skip the removal and reapplication commands.

**Observed.** Damage occurred at 0.25 and 1.25 s. The second tick landed after expiration. The target still listed the effect.

**Cause.** [EffectSystem.update](../../game/system/effect.py) counts down the timer. [DamageOverTimeBehaviour.on_tick](../../game/behaviour/effects/damage_over_time.py) schedules damage before checking whether the effect is still active.

**Acceptance criteria.** This run produces exactly one tick. The expired effect disappears from the target. Indefinite effects continue to work.

## BUG-07

**Cooldown completion and the resulting cast have different timestamps.**

In the standard duel, subscribe to `CooldownUnsetEvent` and `CastEvent`. Record `event.time`, `world.now()` and the ability ID in each handler.

**Observed.** The cooldown event carried a timestamp of 2.0167 s. Both the world clock during processing and the resulting cast timestamp read 2.0333 s. The difference is one simulation step. This alone does not establish an attack delay.

**Relevant code.** [GameWorld.update](../../game/world.py) updates cooldowns before [World.update](../../engine/world.py) advances the clock. The scheduler copies the command timestamp to the event.

**Open question.** Should the timestamp represent the calculated time of readiness or the time of processing? Capture the chosen rule in a test before changing the update order.
