"""Finite manual wiring test executed from RAM by mpremote; does not install firmware."""
from machine import Pin
import time

pins = [Pin(number, Pin.OUT, value=0) for number in (2, 3, 4, 5, 6, 7, 8)]
try:
    for pin in pins:
        pin.value(1)
        time.sleep_ms(250)
        pin.value(0)
finally:
    for pin in pins:
        pin.value(0)
