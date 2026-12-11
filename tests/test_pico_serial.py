import json
import threading
import time
import unittest
from unittest.mock import patch

import serial
from app import app
from controller.elevator import Elevator
from hardware.pico_serial import PicoSerial


class FakeSerial:
    def __init__(self, device='E03-PICO-01'):
        self.device = device
        self.lines = []
        self.closed = False
        self.confirmed = threading.Event()

    def write(self, data):
        msg = json.loads(data)
        if msg['type'] == 'hello':
            reply = {'type':'hello_ack','version':1,'seq':msg['seq'],'device':self.device,'firmware':'0.1.0'}
        else:
            reply = {'type':'ack','version':1,'seq':msg['seq'],'status':'ok','outputs':msg['outputs']}
            self.confirmed.set()
        # A stale sequence and diagnostic text must never count as confirmation.
        self.lines.extend([b'boot message\r\n', json.dumps(dict(reply, seq=msg['seq'] + 10)).encode()+b'\n', json.dumps(reply).encode()+b'\n'])
        return len(data)

    def read_until(self, *_):
        return self.lines.pop(0) if self.lines else b''

    def close(self):
        self.closed = True


def wait_for(predicate, timeout=1):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        threading.Event().wait(.005)
    return False


class SerialTests(unittest.TestCase):
    def test_handshake_ack_and_shutdown(self):
        fake = FakeSerial()
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: fake, interval=.01)
        try:
            worker.connect('COM3')
            self.assertTrue(wait_for(lambda: worker.status()['acknowledged'] >= 1))
            status = worker.status()
            self.assertEqual(status['device'], 'E03-PICO-01')
            self.assertEqual(status['confirmed'], status['requested'])
            self.assertTrue(status['confirmed']['floor1'])
        finally:
            worker.stop()
        self.assertTrue(fake.closed)
        self.assertEqual(worker.status()['state'], 'disconnected')
        self.assertIsNone(worker.status()['confirmed'])

    def test_timeout_and_port_errors(self):
        class NoReply(FakeSerial):
            def read_until(self, *_):
                return b''
        fake = NoReply()
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: fake, timeout=.01)
        worker.connect('COM3')
        self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
        worker.stop()
        self.assertEqual(worker.status()['timeouts'], 1)
        self.assertTrue(fake.closed)
        for reason in ('port missing', 'port busy'):
            def fail(*args, **kwargs):
                raise serial.SerialException(reason)
            worker = PicoSerial(Elevator().snapshot, serial_factory=fail)
            worker.connect('COM404')
            self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
            self.assertIn(reason, worker.status()['last_error'])
            worker.stop()

    def test_incompatible_device_and_reconnect(self):
        fake = FakeSerial('OTHER')
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: fake)
        worker.connect('COM3')
        self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
        self.assertIn('incompatible', worker.status()['last_error'])
        worker.stop()
        class WrongVersion(FakeSerial):
            def write(self, data):
                result = super().write(data)
                message = json.loads(self.lines[-1])
                message['version'] = 2
                self.lines[-1] = json.dumps(message).encode() + b'\n'
                return result
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: WrongVersion())
        worker.connect('COM3')
        self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
        self.assertEqual(worker.status()['error_code'], 'incompatible')
        worker.stop()
        valid = FakeSerial()
        attempts = []
        def reconnect(*args, **kwargs):
            attempts.append(1)
            if len(attempts) == 1:
                raise serial.SerialException('disconnected')
            return valid
        worker = PicoSerial(Elevator().snapshot, serial_factory=reconnect, retry_interval=.001)
        try:
            worker.connect('COM3', reconnect=True)
            self.assertTrue(wait_for(lambda: worker.status()['acknowledged'] >= 1))
            self.assertGreaterEqual(worker.status()['reconnections'], 1)
        finally:
            worker.stop()

    def test_disconnect_after_ack_reconnects(self):
        class DropAfterAck(FakeSerial):
            def __init__(self):
                super().__init__()
                self.writes = 0
            def write(self, data):
                self.writes += 1
                if self.writes > 2:
                    raise serial.SerialException('device unplugged')
                return super().write(data)
        first, second = DropAfterAck(), FakeSerial()
        devices = iter([first, second])
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: next(devices), interval=.001, retry_interval=.001)
        try:
            worker.connect('COM3', reconnect=True)
            self.assertTrue(wait_for(lambda: worker.status()['reconnections'] >= 1 and worker.status()['acknowledged'] >= 2))
            self.assertTrue(first.closed)
            self.assertEqual(worker.status()['state'], 'connected')
        finally:
            worker.stop()

    def test_fragmented_response_and_wrong_sequence(self):
        class Fragmented(FakeSerial):
            def read_until(self, *_):
                if not self.lines:
                    return b''
                line = self.lines.pop(0)
                if len(line) > 5:
                    self.lines.insert(0, line[5:])
                    return line[:5]
                return line
        fake = Fragmented()
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: fake)
        try:
            worker.connect('COM3')
            self.assertTrue(wait_for(lambda: worker.status()['acknowledged'] >= 1))
        finally:
            worker.stop()

    def test_only_wrong_sequence_times_out(self):
        class WrongSequence(FakeSerial):
            def write(self, data):
                result = super().write(data)
                self.lines.pop()  # Remove the matching response.
                return result
        fake = WrongSequence()
        worker = PicoSerial(Elevator().snapshot, serial_factory=lambda *a, **k: fake, timeout=.01)
        try:
            worker.connect('COM3')
            self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
            self.assertEqual(worker.status()['acknowledged'], 0)
            self.assertEqual(worker.status()['timeouts'], 1)
        finally:
            worker.stop()

    def test_usb_failure_does_not_stop_virtual_simulation(self):
        elevator = Elevator()
        def disconnected(*args, **kwargs):
            raise serial.SerialException('device disconnected')
        worker = PicoSerial(elevator.snapshot, serial_factory=disconnected)
        try:
            worker.connect('COM3')
            self.assertTrue(wait_for(lambda: worker.status()['state'] == 'error'))
            elevator.call(3, cabin=True)
            elevator.tick(1.0)
            self.assertGreater(elevator.position, 1)
        finally:
            worker.stop()

    def test_connect_endpoint_does_not_wait_for_port_open(self):
        release = threading.Event()
        opening = threading.Event()
        def blocked(*args, **kwargs):
            opening.set()
            release.wait(1)
            raise serial.SerialException('test')
        worker = PicoSerial(Elevator().snapshot, serial_factory=blocked)
        try:
            with patch('app.hardware', worker):
                response = app.test_client().post('/api/hardware/connect', json={'port':'COM3'})
                self.assertEqual(response.status_code, 202)
                self.assertTrue(opening.wait(1))
                self.assertEqual(app.test_client().get('/api/state').status_code, 200)
        finally:
            release.set()
            worker.stop()

    def test_invalid_connect_parameters(self):
        client = app.test_client()
        for payload in ({}, {'port':[]}, {'port':'COM3','reconnect':'true'}, []):
            with self.subTest(payload=payload):
                self.assertEqual(client.post('/api/hardware/connect', json=payload).status_code, 400)

    def test_status_ports_and_disconnect_routes(self):
        client = app.test_client()
        worker = PicoSerial(Elevator().snapshot)
        with patch('app.hardware', worker), patch('app.ports', return_value=[{'device':'COM3','description':'test'}]):
            self.assertEqual(client.get('/api/hardware/status').get_json()['state'], 'disconnected')
            self.assertEqual(client.get('/api/hardware/ports').get_json()['ports'][0]['device'], 'COM3')
            self.assertEqual(client.post('/api/hardware/disconnect').status_code, 202)
        self.assertIsNone(worker.thread)
