# Estado e chamadas

O estado público continua a usar `PARADO`, `EM MOVIMENTO`, `AVARIA` e `PARADA`; o estado das portas é separado: `FECHADA`, `A ABRIR`, `ABERTA`, `A FECHAR`. Não há fases distintas de desaceleração ou inspeção.

```mermaid
stateDiagram-v2
  PARADO --> EM_MOVIMENTO: chamada e verificações aprovadas
  EM_MOVIMENTO --> PARADO: piso atingido
  EM_MOVIMENTO --> AVARIA: falha simulada
  EM_MOVIMENTO --> PARADA: emergência
  AVARIA --> PARADO: falhas libertadas e reset
  PARADA --> PARADO: emergência libertada e reset
```

O pedido inicial escolhe o piso pendente mais próximo; em movimento, a direção é preservada. A cabina atende pedidos interiores e exteriores compatíveis com o sentido, ou pedidos exteriores no ponto de inversão quando já não há pedidos mais à frente. No piso intermédio, um pedido exterior contrário fica pendente enquanto existirem pedidos à frente. As chamadas duplicadas são armazenadas uma vez. A direção `any` continua aceite para clientes antigos.

A chegada só é registada após a posição contínua atingir o piso; `floor` é o último piso confirmado, não a posição arredondada. Após uma avaria, o reset não altera a posição nem elimina entradas de avaria; depois da libertação e do reset, uma nova chamada explícita é necessária para retomar pedidos pendentes. Se a cabina estiver entre pisos, o comando explícito de referenciação virtual regressa ao último piso confirmado, com portas fechadas, sem apagar chamadas ou abrir portas. Uma nova chamada autoriza depois a retoma.

O guia passo a passo é uma simplificação independente, com uma única chamada por cenário; não cobre a gestão coletiva nem a recuperação. Não deve ser interpretado como descrição exaustiva da central.
