# Bancada de sinalização E03

Distribuição comunicada pelo utilizador como montada e testada. Não foi inspecionada nesta implementação.

| GPIO | Pino físico | Indicação |
| --- | ---: | --- |
| GP2 | 4 | Último piso confirmado 1 |
| GP3 | 5 | Último piso confirmado 2 |
| GP4 | 6 | Último piso confirmado 3 |
| GP5 | 7 | Subida virtual |
| GP6 | 9 | Descida virtual |
| GP7 | 10 | Portas virtuais completamente abertas |
| GP8 | 11 | Avaria virtual ou perda de comunicação |
| GND | 8 | Massa comum |

Cada LED externo tem, segundo o utilizador, uma resistência individual de 1 kΩ. O LED de avaria é vermelho; as cores físicas dos restantes LEDs não foram confirmadas nesta implementação. Os pontos coloridos na interface são representações e não identificam as cores físicas.

A comunicação é feita pela consola USB CDC do MicroPython, não por UART nem pelos GP0/GP1. Não alterar ligações com a placa energizada. As saídas são apenas sinalização didática e não constituem proteção elétrica ou funcional.
