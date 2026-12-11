# Integração USB da bancada Pico

O Pico é opcional e atua apenas sobre os sete LEDs confirmados pelo utilizador. A central permanece no computador e o worker consulta uma cópia do `snapshot` fora do lock; nenhum acesso à porta ocorre na importação. O arranque normal é com a bancada desligada. O worker mantém apenas o estado mais recente, envia-o repetidamente e confirma a sequência; erros de USB não interrompem a simulação. A reconexão automática é opcional e abre novamente a mesma porta escolhida, pelo que deve ser usada apenas quando se espera o mesmo dispositivo nessa porta.

Consultar [pinout](HARDWARE_PINOUT.md) e [protocolo](SERIAL_PROTOCOL.md). A documentação oficial distingue a [consola USB no RP2](https://docs.micropython.org/en/v1.27.0/rp2/quickref.html), o [`select.poll`](https://docs.micropython.org/en/latest/library/select.html) e o [`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html). A versão exata do MicroPython instalada não foi confirmada; a compatibilidade real do polling, do arranque e do protocolo necessita de teste na placa.

## Preparação e cópia de segurança

Usa PowerShell na raiz do projeto e substitui `COM3` se necessário. Desliga a bancada na aplicação e fecha terminais ou outros programas que usem a mesma porta. `mpremote` pode interromper ou reiniciar o programa em execução; confirma primeiro o que está ligado. Nenhum dos seguintes comandos foi executado automaticamente nesta implementação.

```powershell
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs ls
$e03Backup = Join-Path (Get-Location) ("pico-backup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Path $e03Backup
```

Para cada ficheiro existente na placa, guarda uma cópia antes de o substituir. Por exemplo, executa apenas as linhas correspondentes a ficheiros apresentados por `fs ls`:

```powershell
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp :main.py (Join-Path $e03Backup 'main.py')
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp :config.py (Join-Path $e03Backup 'config.py')
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp :protocol.py (Join-Path $e03Backup 'protocol.py')
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp :outputs.py (Join-Path $e03Backup 'outputs.py')
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp :session.py (Join-Path $e03Backup 'session.py')
```

Guarda também quaisquer outros ficheiros importantes, incluindo `boot.py`, se existir. Não substituas um ficheiro sem verificar a cópia e o seu conteúdo.

## Teste temporário e instalação

O teste seguinte executa uma sequência curta **a partir de RAM**, sem instalar um programa de arranque. Ativa individualmente GP2–GP8 e termina com as saídas desligadas:

```powershell
.\.venv\Scripts\python.exe -m mpremote connect COM3 run firmware/pico/test_temporary.py
```

Este teste verifica apenas a sequência visual, não o protocolo JSON com a aplicação. Enquanto `mpremote run` mantém a consola USB, PySerial não pode abrir a mesma porta. Montar ficheiros via `mpremote mount` também usa esse canal e não é um teste simultâneo independente do protocolo. Não assumir que fechar o `mpremote` deixa um programa em execução; o comportamento depende da sessão e do firmware instalado.

Depois de rever e aprovar a substituição, copia os módulos e **só por último** `main.py`:

```powershell
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp firmware/pico/config.py :config.py
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp firmware/pico/protocol.py :protocol.py
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp firmware/pico/outputs.py :outputs.py
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp firmware/pico/session.py :session.py
.\.venv\Scripts\python.exe -m mpremote connect COM3 fs cp firmware/pico/main.py :main.py
.\.venv\Scripts\python.exe -m mpremote connect COM3 reset
```

`main.py` passa a iniciar automaticamente depois de reiniciar o Pico, sujeito ao `boot.py` já existente. Estes comandos sobrescrevem os ficheiros com os mesmos nomes. Revê a lista e as cópias de segurança antes de os executar.

## Teste de comunicação e utilização

Fecha `mpremote` e mantém a bancada desligada na aplicação. O teste individual altera fisicamente os LEDs, verifica confirmações, tenta desligar todas as saídas no fim e liberta a porta. Se a comunicação falhar, o watchdog tenta entrar no padrão de perda de comunicação.

```powershell
.\.venv\Scripts\python.exe tools/test_pico_connection.py
.\.venv\Scripts\python.exe tools/test_pico_connection.py --port COM3
```

O primeiro comando lista portas; o segundo testa uma porta. Não executar a ferramenta e a ligação da aplicação em simultâneo. Fecha a ferramenta, inicia a aplicação com `python app.py`, abre `/manutencao`, atualiza a lista de portas, seleciona a porta e clica em **Ligar**. A reconexão é desativada por defeito. A tabela distingue o último estado solicitado do confirmado pelo firmware; não existe medição elétrica.

## Recuperação e problemas

Se o programa contínuo ocupar a consola, desliga primeiro o worker na interface e fecha a ferramenta de teste. Liga um terminal/`mpremote` à porta e tenta `Ctrl+C` para interromper o programa e voltar ao REPL. Se necessário, reinicia a placa e interrompe novamente; o comportamento depende da versão e de `boot.py`. Uma vez no REPL, usa `fs ls` e restaura os ficheiros a partir da cópia de segurança com `mpremote fs cp` após fechar o REPL. Não formates a placa nem removas ficheiros sem conhecer o seu conteúdo.

Uma porta ocupada, ausente, errada ou uma placa no REPL sem este firmware causará erro ou timeout. Um dispositivo com identificação ou versão de protocolo incompatível será rejeitado. Se GP8 piscar, confirma o processo em execução, a porta, as mensagens e as ligações; a simulação continua virtual. As confirmações não verificam alimentação, resistência, polaridade ou corrente do LED.

O padrão de falha só pode piscar enquanto o Pico e o LED tiverem alimentação. Se o
cabo USB for a única fonte de energia e for removido, os LEDs apagam-se. O comportamento
de `poll`, leitura e escrita da consola USB perante desconexão deve ser validado na
versão de MicroPython instalada; não foi verificado nesta implementação.

O ciclo de simulação e o worker são por processo. O modo suportado é um único processo `python app.py` sem reloader. Com WSGI, o gestor deve iniciar e terminar explicitamente `runtime` e `hardware`; múltiplos processos não partilham a central nem devem tentar abrir a mesma porta. Não utilizar esta bancada como sistema de segurança nem para controlar hardware de elevação.
