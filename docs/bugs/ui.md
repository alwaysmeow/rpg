# UI and threading

[All findings](README.md)

The audit ran without a graphical window. The scenarios below identify the checks that still require a live window.

## BUG-08

**A failure in one thread can leave the other running.**

- **Verified with a test renderer.** Supply a renderer whose `run()` raises an exception. [Application.run](../../engine/app.py) skips `simulation.stop()`. Even on a normal exit, the application does not wait for the simulation thread to finish.
- **Code review.** If [Simulation.run](../../engine/simulation.py) raises an exception, [HUDWindow._tick](../../ui/hud_window.py) may keep displaying the last world snapshot while the FPS counter updates. To verify, raise an exception during a test world's update with the window open.

**Acceptance criteria.** When the window closes or the renderer fails, the simulation thread stops before the application exits. If the simulation fails, the main thread receives the error and the user can see that combat has stopped.

## BUG-09

**Right-clicking the log selects a unit underneath it.**

Start the standard duel in a 1100×580 window. Press Tab and right-click inside the log where it overlaps the left unit card. Use Pyglet coordinates (300, 400), measured from the bottom-left corner.

**Code review and layout calculations.** [LogPanel.on_mouse_press](../../ui/panels/log_panel.py) lets right-clicks pass through. [HUDWindow.on_mouse_press](../../ui/hud_window.py) forwards the coordinates to [ArenaPanel.unit_at](../../ui/panels/arena_panel.py). The point lies inside both regions. The window also skips checking the right panel before selecting a card.

**Acceptance criteria.** Clicking inside either overlay leaves the underlying unit selection unchanged. Hiding the overlay and right-clicking the same card opens its stats.

## BUG-10

**Early log entries can remain buffered.**

Send several lines to the function returned by [HUDRenderer.get_sink](../../ui/hud_renderer.py) before creating the window. Then create the window and open the log without sending any more messages.

**Code review.** Only a new message after window creation flushes the buffer. If every message arrived before the window opened, the log can remain empty.

**Acceptance criteria.** The log shows all early entries in their original order the first time it opens. The next message does not duplicate them.

## Risks

Consider these architectural risks during future refactoring.

- [DamageType](../../game/core/damage_type.py) reads colors from `config/ui.json` at import time. Even a headless run depends on UI configuration.
- [SnapshotBuilder](../../game/builder/snapshot.py) copies fields from `__dict__`. [UnitCard](../../ui/hud/unit_card.py) reads the private field `_value_ratio`. Renaming it could silently change how resource bars display values.
- [LogPanel._rebuild_labels](../../ui/panels/log_panel.py) holds the same lock that the simulation thread uses to append log entries. The impact on simulation step time has not been measured.
