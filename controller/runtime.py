"""Explicit, single-process clock for the virtual controller."""
import logging
import time
from threading import Event, Lock, Thread


class SimulationRuntime:
    def __init__(self, elevator, interval=0.05):
        self.elevator = elevator
        self.interval = interval
        self._stop = Event()
        self._lock = Lock()
        self._thread = None

    def start(self):
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop.clear()
            with self.elevator.lock:
                self.elevator.last_tick = time.monotonic()
            self._thread = Thread(target=self._run, name='e03-simulation', daemon=True)
            self._thread.start()

    def _run(self):
        while not self._stop.wait(self.interval):
            try:
                self.elevator.tick()
            except Exception:
                logging.exception('Simulation loop failed')
                self._stop.set()

    def stop(self):
        with self._lock:
            self._stop.set()
            if self._thread:
                self._thread.join(timeout=2)
