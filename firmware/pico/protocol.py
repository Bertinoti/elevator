"""MicroPython-compatible parsing without accessing hardware."""
import json
import config


def parse(line):
    if not line.endswith('\n') or len(line) > config.MAX_LINE:
        raise ValueError('invalid length')
    try:
        msg = json.loads(line)
    except ValueError:
        raise ValueError('invalid JSON')
    if not isinstance(msg, dict) or type(msg.get('version')) is not int or msg['version'] != config.VERSION:
        raise ValueError('invalid version')
    seq = msg.get('seq')
    if type(seq) is not int or seq < 0 or seq > 2147483647:
        raise ValueError('invalid sequence')
    kind = msg.get('type')
    if kind not in ('hello', 'ping', 'get_outputs', 'outputs'):
        raise ValueError('invalid type')
    if kind == 'outputs':
        values = msg.get('outputs')
        if not isinstance(values, dict) or set(values) != set(config.PINS):
            raise ValueError('invalid outputs')
        if any(type(values[k]) is not bool for k in config.PINS):
            raise ValueError('invalid output value')
        if sum(values[k] for k in ('floor1', 'floor2', 'floor3')) > 1 or (values['up'] and values['down']):
            raise ValueError('contradictory outputs')
    return msg


def response(kind, seq, **data):
    msg = {'type': kind, 'version': config.VERSION, 'seq': seq}
    msg.update(data)
    return json.dumps(msg) + '\n'
