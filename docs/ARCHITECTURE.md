# Arquitetura E03

O E03 é exclusivamente uma simulação virtual: nenhuma entrada ou saída representa hardware real.

```mermaid
flowchart LR
  UI[React e guia didático] -->|HTTP| API[Flask]
  API --> C[Central virtual]
  R[Relógio monotónico em thread] --> C
  C --> H[Histórico em memória]
```

`app.py` disponibiliza as páginas `/`, `/passo-a-passo`, `/manutencao` e as rotas JSON. `controller/elevator.py` contém o estado protegido por `RLock`. `controller/runtime.py` executa `tick` periodicamente, sem depender de GET. O arranque explícito `python app.py` inicia uma única thread e desativa o reloader; o encerramento termina a thread. Testes podem avançar o controlador com `tick(segundos)`.

**Limitação:** a importação WSGI, incluindo `flask run`, não inicia a thread automaticamente; é necessário iniciar explicitamente `runtime.start()` e chamar `runtime.stop()` no encerramento do processo. Cada processo mantém estado e thread próprios: não usar múltiplos workers como se partilhassem uma central. Este mecanismo não é um serviço em tempo real nem um controlador físico.

`static/js/elevator.js` é um cliente antigo que a página atual não carrega; permanece no projeto para não apagar ficheiros existentes. O guia é independente e continua a gerar uma sequência ilustrativa em JavaScript. A manutenção é uma página informativa, sem comandos reais ou modo de inspeção.
