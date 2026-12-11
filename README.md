# E03 — Simulador didático de elevador

Aplicação web local para demonstrar o funcionamento de um elevador virtual de três
pisos. O projeto inclui chamadas de cabina e de piso, controlo de portas, verificações
de segurança simuladas, avarias, histórico detalhado e um guia interativo passo a passo.
A interface está disponível em português, inglês e espanhol.

A central é virtual e não controla máquinas de elevação. Opcionalmente, pode enviar
estados a uma bancada de sete LEDs por USB através de um Pico. A integração e as
condições virtuais não constituem um sistema de segurança.

## Requisitos

- Windows e Python 3.12 (ou versão compatível).
- Dependências Python listadas em `requirements.txt` (Flask e PySerial 3.5).
- Navegador moderno.

O Raspberry Pi, o Pico e os sensores não são necessários para executar o simulador.
O comando `py` não está disponível em todos os computadores; os comandos abaixo usam
diretamente o executável Python instalado.

## Iniciar no Windows

Abre PowerShell na pasta do projeto:

```powershell
cd "C:\Users\jeffe\OneDrive\Documentos\GitHub\elevator"
```

Se o ambiente virtual `.venv` já existir:

```powershell
.\.venv\Scripts\python.exe app.py
```

Se for a primeira execução, cria o ambiente e instala as dependências. Ajusta o caminho
do executável se o Python estiver instalado noutro local:

```powershell
$python = "$env:LocalAppData\Programs\Python\Python312\python.exe"
& $python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Abre `http://127.0.0.1:5000`. O guia passo a passo está em
`http://127.0.0.1:5000/passo-a-passo`. Para parar o servidor, usa `Ctrl+C` no terminal.

Executar os testes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## O que o simulador demonstra

- Movimento virtual de uma cabina entre três pisos e chamadas interiores e exteriores.
- A sequência: fechar portas, verificar condições, deslocar, parar e nivelar, abrir
  portas, aguardar o temporizador e fechar portas.
- Bloqueio da marcha quando as verificações simuladas de emergência, portas/fechos,
  posição, carga ou motor/variador falham.
- Avarias ativáveis, estado da cabina e histórico cronológico das decisões.
- Guia didático configurável, que avança uma etapa por clique e interrompe a sequência
  quando uma condição de segurança falha.

O histórico é mantido em memória e não sobrevive ao reinício do servidor. Tempos,
sensores, avarias e verificações são simulações, não medições físicas.

A execução `python app.py` inicia um ciclo temporal virtual independente dos pedidos
HTTP. A central é por processo; servidores com múltiplos workers não partilham o
estado. O reloader está desativado. Outros servidores WSGI exigem arranque e paragem
explícitos de `runtime` num único processo: ver [arquitetura](docs/ARCHITECTURE.md).

As chamadas exteriores distinguem subida e descida. A avaria tem de ser libertada
antes do reset; se houver chamadas pendentes, seleciona uma chamada para retomar.
Após uma paragem entre pisos, elimina a avaria, faz reset e usa o comando de
referenciação virtual para regressar ao último piso confirmado, com as portas
fechadas. Seleciona uma chamada para retomar o atendimento.

## Estrutura principal

- `app.py` — aplicação Flask e API local.
- `controller/elevator.py` — lógica e estado da simulação.
- `controller/runtime.py` — atualização temporal no processo do simulador.
- `frontend/` — código React e estilos Tailwind do painel de supervisão.
- `templates/` — páginas do simulador e guia.
- `static/` — ficheiros compilados do painel, guia e traduções.
- `tests/` — testes da lógica.
- [`AI_CONTEXT.md`](./AI_CONTEXT.md) — briefing detalhado para continuar o projeto noutro chat.
- [`docs/STATE_MACHINE.md`](./docs/STATE_MACHINE.md) e [`docs/SAFETY_LOGIC.md`](./docs/SAFETY_LOGIC.md) — comportamento e limites simulados.

## Alterar o painel React

Os ficheiros compilados estão incluídos em `static/react/`, pelo que não é necessário
Node.js para executar a aplicação. Para alterar o painel, instala Node.js 20.19 ou
superior, executa `npm ci` e depois `npm run build`. O Flask serve os ficheiros gerados.
O guia passo a passo continua a usar o JavaScript e CSS existentes.

A página educativa de manutenção está disponível em `/manutencao`. O guia é
montado em React e mantém a lógica JavaScript existente para a sequência didática.

## Bancada USB opcional

A ligação ao Pico começa desligada. O utilizador relatou testes anteriores da
bancada de LEDs, mas o firmware e a integração deste projeto ainda não foram testados
fisicamente nesta implementação. Antes de usar, consulta [integração Pico](docs/PICO_INTEGRATION.md),
[protocolo](docs/SERIAL_PROTOCOL.md) e [pinout](docs/HARDWARE_PINOUT.md). Não instalar
`main.py` sem verificar e guardar os ficheiros existentes na placa. Na página de
manutenção, atualiza a lista de portas, seleciona a porta e clica em **Ligar**.
O estado confirmado representa a resposta do firmware, não uma medição elétrica.

## Segurança

Este software é uma demonstração educativa, não um controlador de elevador real nem um
sistema certificado. Não transportar pessoas, não ligar à rede elétrica e não usar esta
aplicação ou placas Pico para funções de segurança. Uma futura maquete deve ser de baixa
tensão; confirmar tensões, pinouts, alimentação e compatibilidade de cada componente
antes de fazer ligações.
