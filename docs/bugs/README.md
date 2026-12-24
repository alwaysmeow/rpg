# RPG bug tracker

The audit covered game revision `05742f2` on 24 December 2026. All issues remain open. BUG-01 through BUG-06 retain their original report IDs. All times refer to the simulation clock.

| ID | Symptom | Audit evidence |
| --- | --- | --- |
| [BUG-01](combat.md#bug-01) | Unit 0 keeps attacking after death | Reproduced |
| [BUG-02](combat.md#bug-02) | A single death triggers multiple events | Reproduced |
| [BUG-03](combat.md#bug-03) | Autoattacks resume after combat and crash the simulation when no logger is set | Reproduced |
| [BUG-04](combat.md#bug-04) | At 100 max HP, regeneration is 0 instead of 1 HP/s | Reproduced |
| [BUG-05](effects.md#bug-05) | Reapplying an effect restores cancelled ticks | Reproduced |
| [BUG-06](effects.md#bug-06) | An effect deals damage after it expires | Reproduced with a manually set duration |
| [BUG-07](effects.md#bug-07) | The cooldown timestamp differs from the world clock | Measured discrepancy. Timestamp semantics remain open. |
| [BUG-08](ui.md#bug-08) | Threads fail to shut down together after an exception | Test renderer and code review |
| [BUG-09](ui.md#bug-09) | Right-clicks pass through the log panel | Layout calculations and code review |
| [BUG-10](ui.md#bug-10) | Early log entries can remain buffered | Code review |

The [UI architecture risks](ui.md#risks) are listed separately because no failures have been confirmed for them.

## Reproduction setup

Run Python 3.11 from the repository root. Start each scenario with a fresh `GameWorld` and use a time step of 1/60 s unless specified otherwise. The following example runs the standard duel.

```python
import random

from dev.test_scripts import test_script
from engine.system.event.event import EventSystem
from game.core.event import CombatEndEvent, DamageEvent, DeathEvent
from game.world import GameWorld
from ui.logger import Logger

random.seed(42)
world = GameWorld()
test_script(world)
lines, events = [], []
world.logger = Logger(world, sink=lambda text: lines.append(str(text)))
bus = world.get_system(EventSystem).bus
for event_type in (DamageEvent, DeathEvent, CombatEndEvent):
    bus.subscribe(event_type, events.append)

for _ in range(16 * 60):
    world.update(1 / 60)

print(events)
print([line for line in lines if "ERROR" in line])
```

When verifying fixes, check event order and world state. Exact timestamps and the duel outcome may change once health regeneration works correctly.
