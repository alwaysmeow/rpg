import threading
import unittest
from unittest.mock import Mock, patch

from engine.app import Application
from engine.simulation import Simulation


class ApplicationShutdownTests(unittest.TestCase):
    def test_renderer_exit_stops_and_joins_worker(self):
        for error in (None, ValueError("renderer failed")):
            with self.subTest(error=error):
                renderer = Mock()
                renderer.run.side_effect = error
                app = Application(Mock(), renderer)
                with patch("engine.app.threading.Thread") as thread, patch.object(app.simulation, "stop") as stop:
                    if error:
                        with self.assertRaisesRegex(ValueError, "renderer failed"):
                            app.run()
                    else:
                        app.run()
                    stop.assert_called_once_with()
                    thread.return_value.join.assert_called_once_with()

    def test_stop_before_worker_enters_run_is_observed(self):
        sim = Simulation(Mock(), Mock())
        sim.stop()
        sim.update = Mock(side_effect=sim.stop)
        sim.run()
        sim.update.assert_not_called()

    def test_worker_failure_reaches_renderer_and_main_thread(self):
        world = Mock()
        failure = ValueError("world failed")
        worker = []

        def fail(dt):
            worker.append(threading.current_thread())
            raise failure

        world.update.side_effect = fail
        renderer = Mock()
        app = Application(world, renderer)

        def render():
            # A bounded wait avoids hanging even when failure notification breaks.
            for _ in range(200):
                try:
                    app.bridge.latest_snapshot()
                except ValueError as exc:
                    self.assertIs(exc, failure)
                    return
                threading.Event().wait(0.005)
            self.fail("Renderer did not receive the failure")

        renderer.run.side_effect = render
        with self.assertRaises(ValueError) as raised:
            app.run()
        self.assertIs(raised.exception, failure)
        self.assertFalse(worker[0].is_alive())
