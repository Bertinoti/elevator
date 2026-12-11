# Contexto do projeto E03 para um novo chat de IA

Usa este documento como briefing inicial ao continuar o projeto. Confirma o estado real
dos ficheiros antes de alterar código. Distingue sempre o que já existe do que é apenas
uma ideia futura; não afirmes que o hardware está ligado ou testado.

## Mensagem para iniciar a próxima conversa

> Quero continuar o projeto E03, um simulador educativo de elevador de três pisos que
> pretendo, no futuro, integrar numa pequena maquete com Raspberry Pi 4 e placas Pico.
> Lê este contexto e o código existente antes de propor alterações. Ajuda-me a avançar
> gradualmente, começando por confirmar o inventário e as experiências de baixa tensão.
> A central é virtual e existe uma bancada de LEDs relatada como testada; o novo protocolo
> USB ainda carece de validação física. Faz perguntas quando uma decisão de hardware ou comportamento não estiver
> definida e não assumas pinouts, tensões ou modelos que não estejam confirmados.

## Objetivo

Construir um projeto educativo em duas fases:

1. **Simulador virtual:** demonstrar chamadas, sequência de movimento, portas e
   verificações de segurança através de uma aplicação web.
2. **Maquete física futura:** aprender gradualmente sobre sensores, atuadores e controlo
   com Raspberry Pi/Pico, usando apenas uma montagem didática de baixa tensão.

Não é um elevador de transporte de pessoas e não deve ser desenvolvido ou apresentado
como equipamento de segurança certificado.

## Estado confirmado do software

O repositório contém uma aplicação Flask, painel React/Vite/Tailwind, guia didático
com JavaScript e página React de manutenção. O ambiente local usado anteriormente é
Windows, com Python 3.12 e uma `.venv` no projeto.

Funcionalidades existentes:

- Cabina virtual e interface de supervisão para três pisos, atualmente numerados 1, 2
  e 3.
- Chamadas por botões dentro da cabina e botão exterior em cada piso.
- Portas que só podem abrir quando a cabina está parada no piso; ciclo de fecho,
  deslocamento, chegada/paragem/nivelamento, abertura, temporizador e fecho.
- Verificações simuladas de paragem de emergência, encravamentos das portas, posição,
  carga e motor/variador antes da marcha.
- Bloqueio e registo de falhas quando as condições configuradas não são satisfeitas.
- Avarias simuladas de sobrecarga, motor/variador, sensor de posição, encravamento e
  emergência.
- Histórico cronológico limitado a 500 eventos em memória; reiniciar o servidor
  elimina esse histórico.
- Ciclo virtual autónomo iniciado por `python app.py`; outros modos WSGI e múltiplos
  processos têm limitações documentadas em `docs/ARCHITECTURE.md`.
- Chamadas exteriores seletivas por direção, obstáculo virtual, avarias retidas e
  referenciação virtual manual ao último piso confirmado após paragem entre pisos.
- Página `/passo-a-passo` com cenários configuráveis e avanço por botão, uma etapa de
  cada vez.
- Interface em português, inglês e espanhol; a preferência fica no `localStorage`.
- Testes Python em `tests/test_elevator.py`.

Tempos atuais aproximados definidos na lógica: 1,8 s por piso, 1 s para transição das
portas e 4 s com as portas abertas. São apenas valores demonstrativos.

Foi preparado firmware MicroPython e ligação USB opcional para uma bancada de sete
LEDs; a nova integração ainda não foi validada fisicamente nesta implementação.
Não estão implementados comunicação sem fios com Pico, sensores físicos integrados,
motores, SQLite, histórico persistente, várias cabinas ou sistema de segurança
certificado. O projeto não depende de Node-RED.

O utilizador confirmou testes anteriores numa bancada de sete LEDs com resistências
de 1 kΩ: GP2/GP3/GP4 pisos 1/2/3, GP5 subida, GP6 descida, GP7 portas, GP8
avaria e GND no pino físico 8. COM3 é apenas a porta observada, configurável. O
firmware do projeto não foi instalado automaticamente. Ver `docs/PICO_INTEGRATION.md`.

## Iniciar e testar o simulador no Windows

Na pasta do projeto, com `.venv` existente:

```powershell
.\.venv\Scripts\python.exe app.py
```

Depois abrir `http://127.0.0.1:5000`. Guia: `http://127.0.0.1:5000/passo-a-passo`.
Parar com `Ctrl+C`.

Primeira instalação:

```powershell
$python = "$env:LocalAppData\Programs\Python\Python312\python.exe"
& $python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O Python Launcher `py` não estava disponível no computador do utilizador. Se o caminho
acima não existir, localizar o executável Python instalado e substituir `$python`.
Testes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Ficheiros importantes

- `app.py` — páginas Flask e rotas da API.
- `controller/elevator.py` — estado, máquina de estados, verificações, temporizadores e
  histórico da cabina virtual.
- `frontend/main.jsx` e `templates/index.html` — supervisão virtual; `static/js/elevator.js`
  é código anterior não carregado pelo painel atual.
- `templates/walkthrough.html` e `static/js/walkthrough.js` — guia didático.
- `static/js/i18n.js` — traduções PT/EN/ES.
- `tests/test_elevator.py` — testes da lógica.
- `README.md` — resumo do projeto e instruções de arranque.

Rotas conhecidas: `GET /api/state`; `POST /api/call`; `POST /api/door/open`;
`POST /api/door/close`; `POST /api/fault`; `POST /api/reset`.

## Materiais disponíveis — confirmar antes de usar

O inventário foi transcrito de uma conversa anterior e de fotografias. Quantidades,
modelos e identificações marcadas como prováveis não foram confirmadas por inspeção
recente. Não assumir que os componentes estão ligados ou funcionais.

### Placas e montagem

- 1 Raspberry Pi 4, confirmado pelo utilizador; modelo exato e RAM desconhecidos.
- 1 Raspberry Pi Pico RP2040.
- 1 placa aparentemente Pico W; confirmar o modelo.
- 1 placa de expansão Share Pi Pico.
- 1 breadboard.
- 2 cabos USB; confirmar conectores e se transferem dados.
- 1 suporte para 3 pilhas; tipo de pilhas/tensão por confirmar.
- Cabos Dupont de vários tipos; quantidade não registada.

### Sensores e módulos identificados ou prováveis

- HC-SR04 ultrassónico.
- Sensor infravermelho refletivo.
- Provável sensor Hall magnético.
- Sensor de gás da série MQ.
- Sensor infravermelho de chama.
- Sensor de vibração.
- DHT11 de temperatura/humidade.
- Sensor de água e sensor de humidade do solo.
- PIR de movimento e sensor de som.
- Encoder rotativo HW-040.
- Módulo laser.
- Provável sensor de cor TCS3200.
- Módulo RTC.
- Outros módulos óticos por identificar.

### Atuadores, interfaces e passivos

- Servo SG90, motor DC e driver ULN2003.
- Relé marcado SRD-5VDC-SL-C.
- Buzzer, LCD 1602A, barra RGB de 8 LEDs e LEDs individuais.
- Comando infravermelho.
- Dois botões na placa de expansão.
- Resistências identificadas: 100 Ω, 1 kΩ, 5,1 kΩ, 10 kΩ e 100 kΩ.
- Condensadores cerâmicos de valores não registados.

O utilizador quer usar os materiais que já tem. Antes de escolher componentes para um
circuito, pedir fotos nítidas/rótulos quando necessário e confirmar datasheet, pinout,
tensão lógica, alimentação e corrente. Não escolher o sensor só pelo nome aproximado.

## Arquitetura física em consideração — proposta, não decisão final

- **Raspberry Pi 4:** supervisão, interface web e, possivelmente, persistência de dados.
- **Pico RP2040:** controlo local da maquete, entradas/saídas e máquina de estados.
- **Pico W:** talvez comandos e sinalização na cabina ou comunicação sem fios; função
  ainda por decidir.
- USB serial entre Pi 4 e Pico é uma possível primeira ligação; UART ou Wi-Fi entre
  placas são possibilidades posteriores, ainda não escolhidas.

Manter a aplicação web desacoplada do hardware. O adaptador USB atual é limitado a
sinalização e não transfere o controlo da máquina de estados para o Pico.

## Próximas decisões a esclarecer com o utilizador

1. O projeto deve usar pisos 0, 1, 2 ou manter 1, 2, 3? O utilizador já usou “piso 0”
   num exemplo, enquanto o simulador atual apresenta 1–3.
2. Qual é o modelo/RAM do Pi 4 e que sistema operativo está instalado?
3. A segunda placa é realmente um Pico W? Quais são os modelos exatos dos sensores?
4. Qual deve ser o primeiro teste físico: botão/LED, LCD, buzzer ou sensor de posição?
5. O objetivo inicial é começar por uma prova de conceito na breadboard ou desenhar
   primeiro a maquete e o esquema geral?

Não fazer todas as perguntas de uma vez se não forem necessárias para o próximo passo.
Começar pelo que bloqueia uma experiência segura e simples.

## Precauções indispensáveis

- O Pico usa GPIO de 3,3 V e não tolera 5 V. Confirmar os níveis de cada módulo; em
  particular, não ligar diretamente a saída `ECHO` do HC-SR04 a um GPIO sem confirmar
  que o sinal foi adaptado para 3,3 V.
- Não alimentar motor ou servo diretamente por GPIO. Verificar driver, corrente,
  alimentação externa adequada e referência comum conforme os datasheets.
- O ULN2003 é apropriado para certos motores de passo/indutivos, não é um driver universal
  para qualquer motor DC.
- Usar laser apenas com precauções adequadas e sem apontar para os olhos.
- Nunca ligar a tensão de rede, transportar pessoas ou testar mecanismos perigosos.
- Nenhum software, sensor, relé ou Pico deste projeto deve ser tratado como proteção
  certificada de elevador.

## Referência de contexto anterior

Conversa partilhada pelo utilizador, com informação inicial do projeto e materiais:
https://chatgpt.com/share/6b19305a-c928-83ed-831f-fc2d5f5a9921

As fotografias não estão guardadas no repositório. Tratar esse inventário como provisório
até ser revisto com o utilizador.
