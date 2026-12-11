"""Optional serial worker. Serial I/O never runs under the elevator lock."""
import copy
import json
import logging
import threading
import time

import serial
from serial.tools import list_ports

from . import protocol
from .output_mapper import map_outputs


def ports():
    return [{'device': port.device, 'description': port.description} for port in list_ports.comports()]


class PicoSerial:
    def __init__(self, snapshot, serial_factory=serial.Serial, interval=.1, timeout=.8, retry_interval=1):
        self.snapshot = snapshot
        self.serial_factory = serial_factory
        self.interval, self.timeout, self.retry_interval = interval, timeout, retry_interval
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.thread = None
        self.seq = 0
        self._incoming = b''
        self._discarding = False
        self._last_ack_monotonic = None
        self.data = {'state': 'disconnected', 'port': None, 'device': None, 'firmware': None,
                     'protocol': None, 'last_error': None, 'error_code': None, 'last_ack': None, 'requested': None,
                     'confirmed': None, 'sent': 0, 'acknowledged': 0, 'errors': 0,
                     'timeouts': 0, 'reconnections': 0, 'reconnect': False}

    def status(self):
        with self.lock:
            data = copy.deepcopy(self.data)
            data['active'] = bool(self.thread and self.thread.is_alive())
            last_ack_monotonic = self._last_ack_monotonic
        data['seconds_since_ack'] = None if last_ack_monotonic is None else max(0, time.monotonic() - last_ack_monotonic)
        return data

    def connect(self, port, reconnect=False):
        if not isinstance(port, str) or not port.strip() or len(port) > 256 or any(ord(c) < 32 for c in port) or type(reconnect) is not bool:
            raise ValueError('invalid port or reconnect flag')
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise RuntimeError('connection already active or stopping')
            self.stop_event.clear()
            self._last_ack_monotonic = None
            self.data.update(state='connecting', port=port.strip(), reconnect=reconnect,
                             device=None, firmware=None, protocol=None, last_error=None, error_code=None,
                             requested=None, confirmed=None, last_ack=None)
            self.thread = threading.Thread(target=self._run, name='e03-pico', daemon=True)
            self.thread.start()

    def disconnect(self):
        with self.lock:
            self.data['state'] = 'disconnecting' if self.thread and self.thread.is_alive() else 'disconnected'
            self.stop_event.set()

    def stop(self):
        self.disconnect()
        thread = self.thread
        if thread and thread is not threading.current_thread():
            thread.join(timeout=3)

    def _exchange(self, connection, kind, expected, **fields):
        self.seq = (self.seq % 2147483647) + 1
        seq = self.seq
        payload = {'type': kind, 'version': protocol.VERSION, 'seq': seq, **fields}
        encoded = protocol.encode(payload)
        if connection.write(encoded) != len(encoded):
            raise OSError('incomplete serial write')
        with self.lock:
            self.data['sent'] += 1
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline and not self.stop_event.is_set():
            chunk = connection.read_until(b'\n', protocol.MAX_LINE + 1)
            if not chunk:
                continue
            if self._discarding:
                if chunk.endswith(b'\n'):
                    self._discarding = False
                continue
            self._incoming += chunk
            if len(self._incoming) > protocol.MAX_LINE:
                self._incoming = b''
                self._discarding = not chunk.endswith(b'\n')
                continue
            if not self._incoming.endswith(b'\n'):
                continue
            line, self._incoming = self._incoming, b''
            try:
                response = protocol.decode(line)
            except ValueError:
                try:
                    raw = json.loads(line.decode('utf-8'))
                    if (isinstance(raw, dict) and raw.get('seq') == seq and raw.get('type') == expected
                            and (type(raw.get('version')) is not int or raw.get('version') != protocol.VERSION)):
                        raise RuntimeError('incompatible protocol version')
                except (UnicodeDecodeError, ValueError):
                    pass
                continue  # REPL output and malformed lines are not acknowledgements.
            if response['seq'] != seq:
                continue
            if response['type'] == 'error':
                raise ValueError('device rejected message')
            if response['type'] == expected:
                return response
        raise TimeoutError('timeout waiting for ' + expected)

    def _run(self):
        first = True
        while not self.stop_event.is_set():
            connection = None
            try:
                if not first:
                    with self.lock:
                        self.data['reconnections'] += 1
                first = False
                connection = self.serial_factory(self.data['port'], baudrate=115200, timeout=.1, write_timeout=.2)
                self._incoming = b''
                self._discarding = False
                if self.stop_event.is_set():
                    break
                hello = self._exchange(connection, 'hello', 'hello_ack')
                if hello.get('device') != protocol.DEVICE or not isinstance(hello.get('firmware'), str) or not hello['firmware']:
                    raise ValueError('incompatible device')
                with self.lock:
                    self.data.update(device=hello['device'], firmware=hello['firmware'], protocol=hello['version'], last_error=None, error_code=None)
                while not self.stop_event.is_set():
                    values = map_outputs(self.snapshot())
                    with self.lock:
                        self.data['requested'] = values
                    ack = self._exchange(connection, 'outputs', 'ack', outputs=values)
                    if ack.get('status') != 'ok' or protocol.validate_outputs(ack.get('outputs')) != values:
                        raise ValueError('invalid output acknowledgement')
                    with self.lock:
                        self._last_ack_monotonic = time.monotonic()
                        self.data.update(state='connected', confirmed=values, last_ack=time.time())
                        self.data['acknowledged'] += 1
                    self.stop_event.wait(self.interval)
            except Exception as exc:
                if not self.stop_event.is_set():
                    logging.getLogger(__name__).warning('Pico communication failed: %s', exc)
                    with self.lock:
                        self.data['errors'] += 1
                        if isinstance(exc, TimeoutError):
                            self.data['timeouts'] += 1
                        error_code = ('timeout' if isinstance(exc, TimeoutError) else
                                      'incompatible' if 'incompatible' in str(exc) else
                                      'invalid_data' if isinstance(exc, ValueError) else 'serial')
                        self.data.update(state='error', last_error=str(exc), error_code=error_code, confirmed=None)
            finally:
                if connection is not None:
                    try:
                        connection.close()
                    except (serial.SerialException, OSError):
                        pass
            if not self.data['reconnect'] or self.stop_event.wait(self.retry_interval):
                break
            with self.lock:
                self.data['state'] = 'connecting'
        with self.lock:
            if self.stop_event.is_set():
                self.data['state'] = 'disconnected'
            self.data['confirmed'] = None
