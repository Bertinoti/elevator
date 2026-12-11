# E03 — Simulador didático de elevador

Aplicação web local para demonstrar o funcionamento de um elevador virtual de três
pisos. O projeto inclui chamadas de cabina e de piso, controlo de portas, verificações
de segurança simuladas, avarias, histórico detalhado e um guia interativo passo a passo.
A interface está disponível em português, inglês e espanhol.

Esta versão é exclusivamente virtual. Não controla hardware real e não é um sistema de
segurança. A futura integração com Raspberry Pi e Pico, para uma pequena maquete de
baixa tensão, ainda não foi implementada.

## Requisitos

- Windows e Python 3.12 (ou versão compatível).
- Dependências Python listadas em `requirements.txt` (Flask).
- Navegador moderno.

O Raspberry Pi, os Pico e os sensores não são necessários para executar o simulador.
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

## Estrutura principal

- `app.py` — aplicação Flask e API local.
- `controller/elevator.py` — lógica e estado da simulação.
- `frontend/` — código React e estilos Tailwind do painel de supervisão.
- `templates/` — páginas do simulador e guia.
- `static/` — ficheiros compilados do painel, guia e traduções.
- `tests/` — testes da lógica.
- [`AI_CONTEXT.md`](./AI_CONTEXT.md) — briefing detalhado para continuar o projeto noutro chat.

## Alterar o painel React

Os ficheiros compilados estão incluídos em `static/react/`, pelo que não é necessário
Node.js para executar a aplicação. Para alterar o painel, instala Node.js 20.19 ou
superior, executa `npm ci` e depois `npm run build`. O Flask serve os ficheiros gerados.
O guia passo a passo continua a usar o JavaScript e CSS existentes.

A página educativa de manutenção está disponível em `/manutencao`. O guia é
montado em React e mantém a lógica JavaScript existente para a sequência didática.

## Segurança

Este software é uma demonstração educativa, não um controlador de elevador real nem um
sistema certificado. Não transportar pessoas, não ligar à rede elétrica e não usar esta
aplicação ou placas Pico para funções de segurança. Uma futura maquete deve ser de baixa
tensão; confirmar tensões, pinouts, alimentação e compatibilidade de cada componente
antes de fazer ligações.
