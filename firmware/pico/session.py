"""Protocol session and timeout policy, independent of GPIO and USB I/O."""
import config
import protocol


class Session:
    def __init__(self, now, ticks_diff):
        self.ticks_diff = ticks_diff
        self.last_valid = now
        self.timed_out = False
        self.synced = False
        self.values = {name: False for name in config.PINS}

    def advance(self, now):
        if self.ticks_diff(now, self.last_valid) >= config.TIMEOUT_MS:
            self.timed_out = True
            self.synced = False
        if self.timed_out:
            blink = (now // config.BLINK_MS) % 2 == 0
            return {name: bool(blink) if name == 'fault' else False for name in config.PINS}
        return dict(self.values)

    def accept(self, line, now):
        msg = protocol.parse(line)
        kind, seq = msg['type'], msg['seq']
        self.advance(now)
        self.last_valid = now
        if kind == 'hello':
            return protocol.response('hello_ack', seq, device=config.DEVICE, firmware=config.FIRMWARE)
        if kind == 'ping':
            return protocol.response('pong', seq)
        if kind == 'get_outputs':
            return protocol.response('outputs_state', seq, outputs=self.advance(now), synced=self.synced)
        self.values = dict(msg['outputs'])
        self.timed_out = False
        self.synced = True
        return protocol.response('ack', seq, status='ok', outputs=self.values)
