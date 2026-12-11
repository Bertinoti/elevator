from machine import Pin
from time import sleep

# Sinalização dos pisos
piso1 = Pin(2, Pin.OUT)
piso2 = Pin(3, Pin.OUT)
piso3 = Pin(4, Pin.OUT)

# Sinalização de funcionamento
subida = Pin(5, Pin.OUT)
descida = Pin(6, Pin.OUT)
portas = Pin(7, Pin.OUT)
avaria = Pin(8, Pin.OUT)

pisos = {
    1: piso1,
    2: piso2,
    3: piso3
}

leds = [
    piso1, piso2, piso3,
    subida, descida, portas, avaria
]


def desligar_tudo():
    for led in leds:
        led.off()


def indicar_piso(piso):
    for led in pisos.values():
        led.off()

    pisos[piso].on()
    print("Piso:", piso)


def abrir_portas():
    print("Portas abertas")
    portas.on()
    sleep(4)
    portas.off()
    print("Portas fechadas")


def teste_elevador():
    desligar_tudo()

    print("E03 - Inicio do teste")

    indicar_piso(1)
    abrir_portas()

    # Subida
    print("Elevador a subir")
    subida.on()

    sleep(1.8)
    indicar_piso(2)

    sleep(1.8)
    indicar_piso(3)

    subida.off()
    abrir_portas()

    # Descida
    print("Elevador a descer")
    descida.on()

    sleep(1.8)
    indicar_piso(2)

    sleep(1.8)
    indicar_piso(1)

    descida.off()
    abrir_portas()

    # Teste de alarme
    print("Teste de avaria")

    for _ in range(5):
        avaria.on()
        sleep(0.5)
        avaria.off()
        sleep(0.5)

    print("Teste concluido")


try:
    teste_elevador()
finally:
    desligar_tudo()