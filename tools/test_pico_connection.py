"""Manual LED bench test; never runs on import or from the web application."""
import argparse
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import serial
from hardware import protocol
from hardware.pico_serial import PicoSerial, ports


def main():
    parser = argparse.ArgumentParser(description='Test the optional E03 Pico LED bench')
    parser.add_argument('--port', help='Serial port, e.g. COM3; omit to list ports')
    args = parser.parse_args()
    if not args.port:
        for port in ports():
            print(f"{port['device']}: {port['description']}")
        return 0
    worker = PicoSerial(lambda: {})
    connection = None
    off = {name: False for name in protocol.OUTPUTS}
    ready = False
    result = 0
    try:
        connection = serial.Serial(args.port, baudrate=115200, timeout=.1, write_timeout=.2)
        hello = worker._exchange(connection, 'hello', 'hello_ack')
        if hello.get('device') != protocol.DEVICE or not isinstance(hello.get('firmware'), str):
            raise ValueError('incompatible device')
        ready = True
        print('Device:', hello['device'], 'firmware:', hello['firmware'], 'protocol:', hello['version'])
        current = worker._exchange(connection, 'get_outputs', 'outputs_state')
        protocol.validate_outputs(current.get('outputs'))
        print('Current firmware state:', current['outputs'], 'synchronised:', current.get('synced'))
        def display(values):
            ack = worker._exchange(connection, 'outputs', 'ack', outputs=values)
            if ack.get('status') != 'ok' or protocol.validate_outputs(ack.get('outputs')) != values:
                raise ValueError('invalid acknowledgement')
        for name in protocol.OUTPUTS:
            print('Testing:', name)
            display(dict(off, **{name: True}))
            time.sleep(.5)
        for values in (dict(off, floor1=True), dict(off, floor1=True, up=True),
                       dict(off, floor2=True, up=True), dict(off, floor3=True, doors=True)):
            display(values)
            time.sleep(.5)
        print('All messages acknowledged.')
    except (OSError, ValueError, TimeoutError, serial.SerialException) as exc:
        print('Test failed:', exc, file=sys.stderr)
        result = 1
    finally:
        if connection is not None:
            if ready:
                try:
                    ack = worker._exchange(connection, 'outputs', 'ack', outputs=off)
                    if ack.get('status') != 'ok' or protocol.validate_outputs(ack.get('outputs')) != off:
                        raise ValueError('invalid all-off acknowledgement')
                    print('All-off acknowledged.')
                except (OSError, ValueError, TimeoutError, serial.SerialException):
                    print('All-off could not be confirmed; device watchdog applies.', file=sys.stderr)
                    result = 1
            connection.close()
    return result


if __name__ == '__main__':
    sys.exit(main())
