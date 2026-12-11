# Condições simuladas

Estas regras são apenas educativas, não são um circuito de segurança nem permitem utilização com pessoas ou equipamento físico.

- A abertura manual é recusada se a cabina estiver em movimento, fora de um piso, com sensor de posição em falha ou com avaria retida. Uma abertura em curso não é reiniciada; o comando durante o fecho reabre.
- A marcha exige portas fechadas, ausência de falha de portas, posição nivelada, ausência de sobrecarga, falha de motor e emergência. Uma falha ativa fica retida até ser libertada e reconhecida com reset.
- Uma avaria durante o movimento interrompe o movimento virtual; durante uma transição de porta, a avaria retida congela o avanço. Todas as avarias são tratadas conservadoramente como bloqueio; não representam uma análise de risco de um elevador real.
- O obstáculo virtual reabre as portas durante o fecho e mantém as portas abertas enquanto ativo. Não modela um sensor físico nem o movimento parcial das folhas.
- A referenciação virtual exige avarias libertadas, reset, portas fechadas e ausência de obstáculo; regressa ao último piso confirmado. Não modela sensores reais ou um procedimento de resgate.
- Os tempos de movimento, abertura, permanência e fecho são constantes configuráveis da classe `Elevator`. A central não modela encravamento como sinal independente, velocidades ou desaceleração. O indicador `doorLocked` é derivado da porta fechada e da ausência da avaria de portas.

Não há comandos de manutenção ou inspeção da manobra. A página de manutenção inclui ligação opcional a uma bancada de LEDs, que não modifica as regras da central. Antes de qualquer integração física adicional serão necessárias arquitetura própria, avaliação de riscos, especificações e validação por profissionais competentes, sem reutilizar estes indicadores como proteção física.
