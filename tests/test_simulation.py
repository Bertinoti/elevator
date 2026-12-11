import unittest
from unittest.mock import patch
from threading import Event

from app import app
from controller.elevator import Elevator
from controller.runtime import SimulationRuntime


def advance(elevator, seconds, step=0.1):
    while seconds > 1e-8:
        delta = min(seconds, step)
        elevator.tick(delta)
        seconds -= delta


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.e = Elevator()

    def test_initial_state(self):
        state = self.e.snapshot()
        self.assertEqual((state['floor'], state['position'], state['door']), (1, 1, 'FECHADA'))

    def test_call_at_current_floor_opens_doors(self):
        self.e.call(1, cabin=True)
        self.assertEqual(self.e.door, 'A ABRIR')
        self.assertFalse(self.e.cabin_calls)

    def test_trip_up_and_down(self):
        self.e.call(3, cabin=True)
        advance(self.e, 3.7)
        self.assertEqual((self.e.position, self.e.last_confirmed_floor), (3, 3))
        advance(self.e, 6.2)
        self.e.call(1, cabin=True)
        advance(self.e, 3.7)
        self.assertEqual((self.e.position, self.e.last_confirmed_floor), (1, 1))

    def test_duplicate_calls_are_not_duplicated(self):
        self.e.call(3, cabin=True)
        self.e.call(3, cabin=True)
        self.assertEqual(self.e.cabin_calls, {3})
        self.assertEqual(sum(item['message'] == 'Chamada da cabina: piso 3' for item in self.e.history), 1)

    def test_selective_up_and_direction_reversal(self):
        self.e.call(3, cabin=True)
        self.e.call(2, direction='down')
        self.e.call(2, direction='up')
        advance(self.e, 1.9)
        self.assertEqual(self.e.position, 2)
        self.assertIn((2, 'down'), self.e.hall_calls)
        self.assertNotIn((2, 'up'), self.e.hall_calls)
        advance(self.e, 8.2)
        self.assertEqual(self.e.position, 3)
        advance(self.e, 8.2)
        self.assertEqual(self.e.position, 2)
        self.assertFalse(self.e.hall_calls)

    def test_new_call_beyond_target_does_not_strand_elevator(self):
        self.e.call(2, direction='down')
        self.e.call(3, cabin=True)
        advance(self.e, 3.7)
        self.assertEqual(self.e.position, 3)
        self.assertIn((2, 'down'), self.e.hall_calls)

    def test_door_cycle_waits_then_closes(self):
        self.e.open_door()
        advance(self.e, 1.1)
        self.assertEqual(self.e.door, 'ABERTA')
        advance(self.e, 3.0)
        self.assertEqual(self.e.door, 'ABERTA')
        advance(self.e, 1.1)
        self.assertEqual(self.e.door, 'A FECHAR')
        advance(self.e, 1.1)
        self.assertEqual(self.e.door, 'FECHADA')

    def test_opening_and_closing_times_are_independent(self):
        self.e.DOOR_OPENING_SECONDS = 2
        self.e.DOOR_CLOSING_SECONDS = 3
        self.e.open_door()
        advance(self.e, 1)
        self.assertAlmostEqual(self.e.snapshot()['doorProgress'], 50, delta=1)
        advance(self.e, 1.1)
        self.e.close_door()
        advance(self.e, 1.5)
        self.assertEqual(self.e.door, 'A FECHAR')
        self.assertAlmostEqual(self.e.snapshot()['doorProgress'], 50, delta=1)

    def test_open_command_reopens_while_closing(self):
        self.e.open_door()
        advance(self.e, 1.1)
        self.e.close_door()
        self.e.open_door()
        self.assertEqual(self.e.door, 'A ABRIR')

    def test_obstacle_reopens_and_holds_door(self):
        self.e.open_door()
        advance(self.e, 1.1)
        self.e.close_door()
        self.e.set_obstacle(True)
        self.assertEqual(self.e.door, 'A ABRIR')
        advance(self.e, 8)
        self.assertEqual(self.e.door, 'ABERTA')
        self.e.set_obstacle(False)
        advance(self.e, 5.2)
        self.assertEqual(self.e.door, 'FECHADA')

    def test_selective_down(self):
        self.e.position = 3.0
        self.e.last_confirmed_floor = 3
        self.e.call(1, cabin=True)
        self.e.call(2, direction='up')
        self.e.call(2, direction='down')
        advance(self.e, 1.9)
        self.assertEqual(self.e.position, 2)
        self.assertIn((2, 'up'), self.e.hall_calls)
        self.assertNotIn((2, 'down'), self.e.hall_calls)
        advance(self.e, 16.4)
        self.assertEqual(self.e.position, 2)
        self.assertFalse(self.e.hall_calls)

    def test_doors_block_motion(self):
        self.e.open_door()
        self.e.call(3, cabin=True)
        self.assertNotEqual(self.e.state, 'EM MOVIMENTO')
        self.assertNotEqual(self.e.door, 'FECHADA')

    def test_fault_interrupts_without_teleport_or_restart(self):
        self.e.call(3, cabin=True)
        advance(self.e, 0.6)
        position = self.e.position
        self.e.set_fault('motor', True)
        self.e.set_fault('motor', False)
        advance(self.e, 2)
        self.assertEqual(self.e.position, position)
        self.assertEqual(self.e.state, 'AVARIA')
        self.e.reset()
        self.assertEqual(self.e.position, position)

    def test_explicit_reference_returns_to_last_floor_without_opening(self):
        self.e.call(3, cabin=True)
        advance(self.e, .8)
        self.e.set_fault('motor', True)
        self.assertFalse(self.e.reference())
        self.e.set_fault('motor', False)
        self.e.reset()
        self.assertTrue(self.e.reference())
        self.e.call(2, cabin=True)
        self.assertTrue(self.e.referencing)
        advance(self.e, 1)
        self.assertEqual(self.e.position, 1)
        self.assertEqual(self.e.door, 'FECHADA')
        self.assertTrue(self.e.resume_required)
        self.assertEqual(self.e.cabin_calls, {2, 3})
        advance(self.e, 1)
        self.assertEqual(self.e.position, 1)
        self.e.call(3, cabin=True)
        self.assertEqual(self.e.state, 'EM MOVIMENTO')

    def test_emergency_stops_motion(self):
        self.e.call(3, cabin=True)
        advance(self.e, .5)
        self.e.set_fault('emergency', True)
        position = self.e.position
        advance(self.e, 3)
        self.assertEqual(self.e.position, position)
        self.assertEqual(self.e.state, 'PARADA')

    def test_sensor_fault_prevents_opening(self):
        self.e.set_fault('sensor', True)
        self.e.open_door()
        self.assertEqual(self.e.door, 'FECHADA')

    def test_fault_during_door_transition_freezes_until_reset(self):
        self.e.open_door()
        self.e.set_fault('door', True)
        remaining = self.e.door_timer
        advance(self.e, 2)
        self.assertEqual(self.e.door_timer, remaining)
        self.e.set_fault('door', False)
        self.e.reset()
        advance(self.e, 1.1)
        self.assertEqual(self.e.door, 'ABERTA')

    def test_emergency_while_descending(self):
        self.e.position = 3.0
        self.e.last_confirmed_floor = 3
        self.e.call(1, cabin=True)
        advance(self.e, .5)
        self.e.set_fault('emergency', True)
        position = self.e.position
        advance(self.e, 3)
        self.assertEqual(self.e.position, position)
        self.assertEqual(self.e.state, 'PARADA')

    def test_history_has_fault_metadata(self):
        self.e.set_fault('motor', True)
        event = next(item for item in self.e.history if item.get('faultCode') == 'motor')
        self.assertEqual(event['severity'], 'warning')
        self.assertEqual(event['category'], 'fault')
        self.assertTrue(event['timestamp'])

    def test_history_is_bounded(self):
        for i in range(600):
            self.e._log(str(i))
        self.assertEqual(len(self.e.history), self.e.HISTORY_LIMIT)
        self.assertEqual(self.e.history[-1]['message'], '599')

    def test_state_query_is_read_only(self):
        client = app.test_client()
        before = self.e.snapshot()
        with patch('app.elevator', self.e):
            for _ in range(3):
                self.assertEqual(client.get('/api/state').status_code, 200)
        self.assertEqual(before, self.e.snapshot())

    def test_invalid_api_payloads(self):
        client = app.test_client()
        for payload in ({'floor': True}, {'floor': 4}, {'floor': 2, 'cabin': 'false'}, {'floor': 1, 'direction': 'down'}, []):
            with self.subTest(payload=payload):
                self.assertEqual(client.post('/api/call', json=payload).status_code, 400)
        for payload in ({'name': [], 'active': True}, {'name':'motor','active':'false'}, {}):
            with self.subTest(payload=payload):
                self.assertEqual(client.post('/api/fault', json=payload).status_code, 400)
        self.assertEqual(client.post('/api/door/obstacle', json={'active': 'yes'}).status_code, 400)

    def test_door_interlock_fault_blocks_movement(self):
        self.e.set_fault('door', True)
        self.e.call(2, cabin=True)
        self.assertNotEqual(self.e.state, 'EM MOVIMENTO')
        self.assertFalse(self.e.snapshot()['doorLocked'])

    def test_movement_invariants(self):
        self.e.call(3, cabin=True)
        for _ in range(70):
            self.e.tick(.1)
            state = self.e.snapshot()
            if state['motorRunning']:
                self.assertEqual(state['door'], 'FECHADA')
                self.assertTrue(state['doorLocked'])
                self.assertFalse(state['levelled'])

    def test_loop_runs_without_http_and_starts_only_once(self):
        called = Event()
        class FakeElevator:
            def __init__(self):
                from threading import RLock
                self.lock = RLock()
                self.last_tick = 0
            def tick(self):
                called.set()
        runtime = SimulationRuntime(FakeElevator(), interval=.001)
        try:
            runtime.start()
            first = runtime._thread
            runtime.start()
            self.assertIs(first, runtime._thread)
            self.assertTrue(called.wait(1))
        finally:
            runtime.stop()
        self.assertFalse(first.is_alive())

    def test_reset_requires_explicit_call_before_resuming(self):
        self.e.set_fault('overload', True)
        self.e.call(3, cabin=True)
        self.e.set_fault('overload', False)
        self.e.reset()
        advance(self.e, 2)
        self.assertEqual(self.e.position, 1)
        self.assertTrue(self.e.resume_required)
        self.e.call(3, cabin=True)
        self.assertEqual(self.e.state, 'EM MOVIMENTO')


if __name__ == '__main__':
    unittest.main()
