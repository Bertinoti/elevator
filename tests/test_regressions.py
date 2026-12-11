import time
import unittest

from app import app
from controller.elevator import Elevator


class SimulationRegressionTests(unittest.TestCase):
    def test_open_door_waits_for_configured_time(self):
        elevator = Elevator()
        elevator.open_door()
        elevator.door_timer = 0.001
        elevator.last_tick = time.monotonic() - 0.1
        elevator.tick()
        self.assertEqual(elevator.door, 'ABERTA')
        self.assertGreater(elevator.door_timer, 3.9)

    def test_no_arrival_before_reaching_floor(self):
        elevator = Elevator()
        elevator.call(3, cabin=True)
        elevator.position = 2.51
        elevator.last_tick = time.monotonic() - 0.01
        elevator.tick()
        self.assertLess(elevator.position, 3)
        self.assertEqual(elevator.door, 'FECHADA')

    def test_open_door_rejected_between_floors(self):
        elevator = Elevator()
        elevator.position = 1.5
        elevator.open_door()
        self.assertEqual(elevator.door, 'FECHADA')

    def test_reset_does_not_clear_active_fault(self):
        elevator = Elevator()
        elevator.set_fault('motor', True)
        elevator.reset()
        self.assertTrue(elevator.faults['motor'])

    def test_api_rejects_invalid_input(self):
        client = app.test_client()
        self.assertEqual(client.post('/api/call', json={'floor': 99}).status_code, 400)
        self.assertEqual(client.post('/api/fault', json={'name': 'unknown', 'active': True}).status_code, 400)


if __name__ == '__main__':
    unittest.main()
