# Arquitetura E03

A central E03 é uma simulação virtual. Uma bancada USB opcional pode apresentar o
estado em LEDs; não fornece medições físicas nem controla maquinaria de elevação.

```mermaid
flowchart LR
  UI[React e guia didático] -->|HTTP| API[Flask]
  API --> C[Central virtual]
  R[Relógio monotónico em thread] --> C
  C --> H[Histórico em memória]
  C -->|snapshot| P[Worker USB opcional]
  P -->|JSON Lines| LED[Pico: sete LEDs]
```

`app.py` disponibiliza as páginas `/`, `/passo-a-passo`, `/manutencao` e as rotas JSON. `controller/elevator.py` contém o estado protegido por `RLock`. `controller/runtime.py` executa `tick` periodicamente, sem depender de GET. O arranque explícito `python app.py` inicia uma única thread e desativa o reloader; o encerramento termina a thread. Testes podem avançar o controlador com `tick(segundos)`.

**Limitação:** a importação WSGI, incluindo `flask run`, não inicia a thread automaticamente; é necessário iniciar explicitamente `runtime.start()` e chamar `runtime.stop()` no encerramento do processo. Cada processo mantém estado e thread próprios: não usar múltiplos workers como se partilhassem uma central. Este mecanismo não é um serviço em tempo real nem um controlador físico.

`static/js/elevator.js` é um cliente antigo que a página atual não carrega; permanece no projeto para não apagar ficheiros existentes. O guia é independente e continua a gerar uma sequência ilustrativa em JavaScript. A página de manutenção apresenta informação e diagnóstico da bancada, sem comandos de inspeção da manobra.

A página de manutenção também permite ligar ou desligar a bancada de sinalização; não
controla a manobra nem ignora os encravamentos virtuais. O worker apenas abre a porta
após pedido explícito e obtém snapshots sem manter o lock durante I/O. Ver
[integração Pico](PICO_INTEGRATION.md). Ao usar WSGI, além do `runtime`, o processo
deve terminar `hardware.stop()` ao encerrar; múltiplos processos não devem disputar
a mesma porta.
