from dev.test_scripts import test_script
from engine.app import Application
from game.world import GameWorld
from ui.hud_renderer import HUDRenderer
from ui.logger import Logger


class GameApp(Application):
    def __init__(self, engine_config_path="config/engine.json", game_config_path="config/game.json"):
        super().__init__(GameWorld(game_config_path), HUDRenderer(), engine_config_path)
        self.renderer.bridge = self.bridge
        self.renderer.submit = self.world.inputs.put
        self.world.logger = Logger(self.world, sink=self.renderer.get_sink())
        test_script(self.world, prepare=True)
