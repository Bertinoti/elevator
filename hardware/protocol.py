"""Bounded JSON Lines messages for the E03 USB signalling protocol."""
import json
from .output_mapper import OUTPUTS

VERSION = 1
MAX_LINE = 512
DEVICE = 'E03-PICO-01'


def validate_outputs(outputs):
    if not isinstance(outputs, dict) or set(outputs) != set(OUTPUTS) or any(type(outputs[k]) is not bool for k in OUTPUTS):
        raise ValueError('outputs must contain exactly seven booleans')
    if sum(outputs[k] for k in ('floor1', 'floor2', 'floor3')) > 1 or (outputs['up'] and outputs['down']):
        raise ValueError('contradictory outputs')
    return dict(outputs)


def encode(message):
    data = json.dumps(message, separators=(',', ':'), ensure_ascii=True).encode('ascii') + b'\n'
    if len(data) > MAX_LINE:
        raise ValueError('message too long')
    return data


def decode(line):
    if not isinstance(line, bytes) or len(line) > MAX_LINE or not line.endswith(b'\n'):
        raise ValueError('incomplete or oversized line')
    try:
        message = json.loads(line.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ValueError('invalid JSON') from exc
    if not isinstance(message, dict) or message.get('version') != VERSION or type(message.get('version')) is not int or type(message.get('seq')) is not int or not 0 <= message['seq'] <= 2147483647 or not isinstance(message.get('type'), str):
        raise ValueError('invalid envelope')
    return message
