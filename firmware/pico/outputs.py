from machine import Pin
import config


class Outputs:
    def __init__(self):
        self.pins = {name: Pin(pin, Pin.OUT, value=0) for name, pin in config.PINS.items()}
        self.values = {name: False for name in config.PINS}
        self.apply(self.values)

    def apply(self, values):
        # Break-before-make prevents transient simultaneous direction/floor LEDs.
        for name in ('floor1', 'floor2', 'floor3', 'up', 'down'):
            self.pins[name].value(0)
        for name in config.PINS:
            self.pins[name].value(int(values[name]))
        self.values = dict(values)

    def fail_safe(self, red):
        self.apply({name: bool(red) if name == 'fault' else False for name in config.PINS})
