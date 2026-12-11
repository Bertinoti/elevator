"""USB CDC console JSON Lines signalling; not a safety controller."""
import sys
import select
import time
import config
import protocol
from outputs import Outputs
from session import Session


def write_reply(reply):
    try:
        sys.stdout.write(reply)
    except OSError:
        # A disconnected USB host must not stop the timeout loop.
        pass


def run():
    leds = Outputs()
    poller = select.poll()
    poller.register(sys.stdin, select.POLLIN)
    buffer = ''
    discarding = False
    session = Session(time.ticks_ms(), time.ticks_diff)
    last_applied = dict(leds.values)
    try:
        while True:
            now = time.ticks_ms()
            desired = session.advance(now)
            if desired != last_applied:
                leds.apply(desired)
                last_applied = desired
            events = poller.poll(25)
            if not events:
                continue
            if not any(event[1] & select.POLLIN for event in events):
                # USB disconnects can report exceptional events repeatedly.
                time.sleep_ms(25)
                continue
            try:
                char = sys.stdin.read(1)
            except (UnicodeError, OSError):
                buffer = ''
                discarding = True
                continue
            if not char:
                continue
            if ord(char) > 127:
                buffer = ''
                discarding = True
                continue
            if discarding:
                if char == '\n':
                    discarding = False
                continue
            buffer += char
            if len(buffer) > config.MAX_LINE:
                buffer = ''
                discarding = char != '\n'
                continue
            if char != '\n':
                continue
            try:
                reply = session.accept(buffer, time.ticks_ms())
                desired = session.advance(time.ticks_ms())
                if desired != last_applied:
                    leds.apply(desired)
                    last_applied = desired
                write_reply(reply)
            except ValueError:
                write_reply(protocol.response('error', 0, error='invalid_message'))
            buffer = ''
    finally:
        leds.fail_safe(False)


if __name__ == '__main__':
    run()
