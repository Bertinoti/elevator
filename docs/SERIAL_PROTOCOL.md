# Protocolo série E03, versão 1

Transporte: consola USB CDC do MicroPython; o computador abre a porta configurada com 115200 baud nominais. No USB CDC essa velocidade é um parâmetro de compatibilidade da porta, não a velocidade física do barramento USB. Um único programa deve abrir a porta de cada vez.

Cada mensagem é um objeto JSON ASCII terminado por LF, com `type`, `version: 1` e `seq` inteiro entre 0 e 2147483647. O limite é 512 bytes incluindo LF. O Pico rejeita comandos desconhecidos, valores inválidos, objetos de saída incompletos, vários pisos ou ambas as direções. Os sete valores devem ser booleanos, sem chaves adicionais. A validação antecede a escrita em GPIO; as escritas físicas são sequenciais, não atómicas. Antes de ativar um piso ou direção, o firmware desliga os LEDs mutuamente exclusivos para evitar sobreposição transitória.

| Pedido | Resposta | Conteúdo adicional |
| --- | --- | --- |
| `hello` | `hello_ack` | `device: E03-PICO-01`, `firmware` |
| `ping` | `pong` | Sem dados adicionais |
| `get_outputs` | `outputs_state` | `outputs`, `synced` |
| `outputs` | `ack` | `status: ok`, `outputs` aplicadas pelo firmware |

As respostas válidas repetem o `seq` do pedido. Comandos inválidos recebem `error`, `seq: 0`, `error: invalid_message`, quando possível; linhas demasiado longas são descartadas até LF. O computador ignora linhas de arranque/REPL, JSON inválido e respostas com outro número sequencial. Uma confirmação conta apenas se o estado devolvido corresponder integralmente ao pedido. Isto confirma o comando aplicado pelo firmware, não corrente elétrica ou funcionamento físico de um LED.

O worker envia o estado atual a cada 100 ms após cada confirmação; cada envio completo também serve de heartbeat. O prazo inicial da resposta é 0,8 s. Com 2 s sem mensagens válidas, o Pico desliga piso, direção e portas e pisca GP8 a cada 400 ms. Mesmo que volte a receber `hello` ou `ping`, o Pico continua nesse estado até receber um objeto `outputs` completo e válido. GP8 aceso continuamente numa saída válida significa avaria simulada, enquanto o piscar indica perda de comunicação. Os períodos são configuráveis no firmware.

A consola USB também é usada pelo REPL: mensagens de diagnóstico devem ser ignoradas pelo computador e `mpremote` não pode partilhar a porta simultaneamente com a aplicação. O identificador confirma compatibilidade de protocolo, não autentica criptograficamente o dispositivo. Não expor a API Flask a redes não confiáveis.
