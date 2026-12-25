import threading

from engine.bridge import Bridge
from engine.simulation import Simulation

class Application:
    def __init__(self, world, renderer, engine_config_path="config/engine.json"):
        self.bridge = Bridge()
        self.simulation = Simulation(world, self.bridge, engine_config_path)
        self.renderer = renderer

    def _run_simulation(self):
        try:
            self.simulation.run()
        except BaseException as error:
            self.bridge._report_failure(error)

    def run(self):
        thread = threading.Thread(target=self._run_simulation)
        thread.start()
        try:
            self.renderer.run()
        finally:
            self.simulation.stop()
            thread.join()
        # A renderer can exit before it reads the final bridge state.
        self.bridge._raise_if_failed()
    
    @property
    def world(self):
        return self.simulation.world