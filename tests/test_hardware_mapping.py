import unittest
from controller.elevator import Elevator
from hardware.output_mapper import map_outputs


class MappingTests(unittest.TestCase):
    def test_floor_leds(self):
        state = Elevator().snapshot()
        for floor in (1, 2, 3):
            state['floor'] = floor
            out = map_outputs(state)
            self.assertEqual([out['floor1'], out['floor2'], out['floor3']], [floor == i for i in (1, 2, 3)])

    def test_direction_door_and_fault(self):
        state = Elevator().snapshot()
        state.update(state='EM MOVIMENTO', motorRunning=True, direction=1, levelled=False)
        self.assertTrue(map_outputs(state)['up'])
        state['direction'] = -1
        self.assertTrue(map_outputs(state)['down'])
        state.update(state='PARADO', motorRunning=False, direction=0, door='ABERTA', faultLatched=True)
        out = map_outputs(state)
        self.assertTrue(out['doors'] and out['fault'])
        self.assertFalse(out['up'] or out['down'])
        state['faultLatched'] = False
        state['faults']['motor'] = True
        self.assertTrue(map_outputs(state)['fault'])

    def test_invalid_and_contradictory_snapshots(self):
        for changes in ({'floor': True}, {'floor': 4}, {'position': float('nan')}, {'direction': 1},
                        {'motorRunning': True}, {'faults': {'motor': 1}}, {'door': 'unknown'},
                        {'state': 'EM MOVIMENTO', 'motorRunning': True, 'direction': 1, 'door': 'ABERTA'}):
            state = Elevator().snapshot()
            state.update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                map_outputs(state)
