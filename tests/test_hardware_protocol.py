import importlib.util
import pathlib
import sys
import time
import types
import unittest
from unittest.mock import patch

from hardware import protocol
from hardware.pico_serial import PicoSerial
from controller.elevator import Elevator


class ProtocolTests(unittest.TestCase):
    def test_json_round_trip(self):
        message = {'type':'hello', 'version':1, 'seq':42}
        self.assertEqual(protocol.decode(protocol.encode(message)), message)

    def test_rejects_invalid_envelopes(self):
        for value in (b'{', b'{}\n', b'{"type":"hello","version":true,"seq":1}\n',
                      b'{"type":"hello","version":1,"seq":true}\n', b'x' * 513 + b'\n'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                protocol.decode(value)

    def test_outputs_validation(self):
        values = {name: False for name in protocol.OUTPUTS}
        self.assertEqual(protocol.validate_outputs(values), values)
        for changes in ({'up':1}, {'up':True,'down':True}, {'floor1':True,'floor2':True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                protocol.validate_outputs(dict(values, **changes))
        with self.assertRaises(ValueError):
            protocol.validate_outputs({'floor1':True})

    def test_firmware_parser_rejects_partial_or_invalid_without_gpio(self):
        folder = pathlib.Path(__file__).resolve().parents[1] / 'firmware' / 'pico'
        spec = importlib.util.spec_from_file_location('e03_pico_config', folder / 'config.py')
        config = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config)
        with patch.dict(sys.modules, {'config': config}):
            spec = importlib.util.spec_from_file_location('e03_pico_protocol', folder / 'protocol.py')
            firmware = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(firmware)
        values = {name: False for name in protocol.OUTPUTS}
        valid = protocol.encode({'type':'outputs','version':1,'seq':1,'outputs':values}).decode()
        self.assertEqual(firmware.parse(valid)['outputs'], values)
        for line in (valid[:-1], '{}\n', '{bad}\n', protocol.encode({'type':'outputs','version':1,'seq':1,'outputs':{'floor1':True}}).decode(), protocol.encode({'type':'unknown','version':1,'seq':1}).decode()):
            with self.subTest(line=line), self.assertRaises(ValueError):
                firmware.parse(line)

    def test_firmware_watchdog_requires_full_outputs_after_timeout(self):
        folder = pathlib.Path(__file__).resolve().parents[1] / 'firmware' / 'pico'
        def load(name):
            spec = importlib.util.spec_from_file_location('e03_test_' + name, folder / (name + '.py'))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        config = load('config')
        with patch.dict(sys.modules, {'config': config}):
            firmware = load('protocol')
            with patch.dict(sys.modules, {'protocol': firmware}):
                session_module = load('session')
        session = session_module.Session(0, lambda a,b: a-b)
        values = {name: False for name in protocol.OUTPUTS}
        values['floor1'] = True
        send = lambda kind, seq, **kw: protocol.encode({'type':kind,'version':1,'seq':seq,**kw}).decode()
        session.accept(send('outputs', 1, outputs=values), 0)
        self.assertTrue(session.advance(100)['floor1'])
        with self.assertRaises(ValueError):
            session.accept('{bad}\n', 1900)
        self.assertEqual(session.values, values)
        failed = session.advance(2000)
        self.assertFalse(any(failed[k] for k in ('floor1','floor2','floor3','up','down','doors')))
        self.assertNotEqual(session.advance(2000)['fault'], session.advance(2400)['fault'])
        session.accept(send('ping', 2), 2400)
        self.assertFalse(session.synced)
        self.assertFalse(session.advance(2400)['floor1'])
        session.accept(send('outputs', 3, outputs=values), 2500)
        self.assertTrue(session.synced)
        self.assertTrue(session.advance(2500)['floor1'])

    def test_worker_against_firmware_session(self):
        folder = pathlib.Path(__file__).resolve().parents[1] / 'firmware' / 'pico'
        def load(name):
            spec = importlib.util.spec_from_file_location('e03_loop_' + name, folder / (name + '.py'))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        config = load('config')
        with patch.dict(sys.modules, {'config': config}):
            firmware = load('protocol')
            with patch.dict(sys.modules, {'protocol': firmware}):
                session_module = load('session')
        session = session_module.Session(0, lambda a,b: a-b)
        class FirmwareTransport:
            def __init__(self):
                self.reply = b''
                self.closed = False
            def write(self, data):
                self.reply = session.accept(data.decode(), 1).encode()
                return len(data)
            def read_until(self, *_):
                reply, self.reply = self.reply, b''
                return reply
            def close(self):
                self.closed = True
        transport = FirmwareTransport()
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: transport)
        try:
            worker.connect('mock')
            deadline = time.monotonic() + 1
            while not worker.status()['acknowledged'] and time.monotonic() < deadline:
                time.sleep(.005)
            self.assertTrue(worker.status()['confirmed']['floor1'])
            self.assertTrue(session.synced)
        finally:
            worker.stop()
        self.assertTrue(transport.closed)

    def test_gpio_changes_never_overlap_directions_or_floors(self):
        folder = pathlib.Path(__file__).resolve().parents[1] / 'firmware' / 'pico'
        spec = importlib.util.spec_from_file_location('e03_output_config', folder / 'config.py')
        config = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config)
        pins = {}
        class FakePin:
            OUT = 1
            def __init__(self, number, mode, value=0):
                self.number = number
                pins[number] = value
            def value(self, value):
                pins[self.number] = value
                if sum(pins.get(p, 0) for p in (2, 3, 4)) > 1 or sum(pins.get(p, 0) for p in (5, 6)) > 1:
                    raise AssertionError('transient overlap')
        with patch.dict(sys.modules, {'config': config, 'machine': types.SimpleNamespace(Pin=FakePin)}):
            spec = importlib.util.spec_from_file_location('e03_test_outputs', folder / 'outputs.py')
            output_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(output_module)
            out = output_module.Outputs()
            values = {name: False for name in protocol.OUTPUTS}
            out.apply(dict(values, floor1=True, down=True))
            out.apply(dict(values, floor3=True, up=True))
            self.assertEqual(pins[4], 1)
            self.assertEqual(pins[5], 1)
