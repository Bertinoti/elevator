"""Translate validated virtual snapshots into the seven requested LED states."""
import math

OUTPUTS = ('floor1', 'floor2', 'floor3', 'up', 'down', 'doors', 'fault')


def map_outputs(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError('snapshot must be an object')
    floor = snapshot.get('floor')
    direction = snapshot.get('direction')
    motor = snapshot.get('motorRunning')
    latched = snapshot.get('faultLatched')
    faults = snapshot.get('faults')
    door = snapshot.get('door')
    position = snapshot.get('position')
    state = snapshot.get('state')
    levelled = snapshot.get('levelled')
    referencing = snapshot.get('referencing')
    if type(floor) is not int or floor not in (1, 2, 3):
        raise ValueError('invalid confirmed floor')
    if type(direction) is not int or direction not in (-1, 0, 1):
        raise ValueError('invalid direction')
    if any(type(value) is not bool for value in (motor, latched, levelled, referencing)):
        raise ValueError('invalid motor or fault latch')
    if not isinstance(faults, dict) or set(faults) != {'motor', 'overload', 'door', 'sensor', 'emergency'} or any(type(v) is not bool for v in faults.values()):
        raise ValueError('invalid fault inputs')
    if type(position) not in (int, float) or not math.isfinite(position) or not 1 <= position <= 3:
        raise ValueError('invalid position')
    if door not in ('FECHADA', 'A ABRIR', 'ABERTA', 'A FECHAR'):
        raise ValueError('invalid door state')
    if state not in ('PARADO', 'EM MOVIMENTO', 'AVARIA', 'PARADA'):
        raise ValueError('invalid controller state')
    if (motor != (state == 'EM MOVIMENTO') or (motor and (direction == 0 or door != 'FECHADA' or latched or any(faults.values()) or levelled))
            or (not motor and direction != 0) or (referencing and not motor)):
        raise ValueError('contradictory movement state')
    return {'floor1': floor == 1, 'floor2': floor == 2, 'floor3': floor == 3,
            'up': motor and direction == 1, 'down': motor and direction == -1,
            'doors': door == 'ABERTA', 'fault': latched or any(faults.values())}
