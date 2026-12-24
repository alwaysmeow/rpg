from threading import Thread

from dev.test_scripts import test_script
from engine.app import Application
from engine.bridge import Bridge
from engine.simulation import Simulation
from game.core.event import CombatEndEvent
from game.system.combat import CombatSystem
from game.world import GameWorld
from ui.hud_renderer import HUDRenderer
from ui.logger import Logger


class GameApp(Application):
    def __init__(self, engine_config_path="config/engine.json", game_config_path="config/game.json"):
        self._engine_config_path = engine_config_path
        self._game_config_path = game_config_path
        super().__init__(GameWorld(game_config_path), HUDRenderer(), engine_config_path)
        self.renderer.on_restart = self._restart
        self._prepare_duel()

    def _prepare_duel(self):
        self.renderer.bridge = self.bridge
        test_script(self.world)
        self.world.logger = Logger(self.world, sink=self.renderer.get_sink())
        self.world.get_system(CombatSystem).subscribe(CombatEndEvent, self._finish_duel)

    def _finish_duel(self, event):
        # Finish the current update and publish its snapshot before exiting.
        self.simulation.stop()

    def _start_duel(self):
        self._thread = Thread(target=self.simulation.run, daemon=True)
        self._thread.start()

    def _restart(self):
        self._thread.join()
        self.bridge = Bridge()
        world = GameWorld(self._game_config_path)
        self.simulation = Simulation(world, self.bridge, self._engine_config_path)
        self._prepare_duel()
        self._start_duel()

    def run(self):
        self._start_duel()
        try:
            self.renderer.run()
        finally:
            self.simulation.stop()
            self._thread.join()
