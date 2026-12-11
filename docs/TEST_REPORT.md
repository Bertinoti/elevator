# Relatório de verificação

- Linha de base: 4 testes Python existentes, todos aprovados.
- Regressões reproduzidas antes das alterações: temporizador de porta, chegada antecipada, abertura entre pisos, reset que apagava avaria e validação insuficiente da API.
- Bateria final: 38 testes Python, incluindo os 4 anteriores; os testes usam `tick(segundos)` para os cenários virtuais. O teste da thread usa um evento para confirmar que o ciclo corre sem HTTP.
- Compilação: `npm run build`, Vite. Não há comando de testes de frontend configurado em `package.json`.
- Verificações pontuais das chaves de tradução PT/EN/ES foram executadas em Node; não substituem uma revisão das traduções visíveis.
- A inspeção visual por navegador não foi confirmada; testar no ambiente de utilização antes de confiar na apresentação.
- A bateria cobre casos representativos de portas, chamadas seletivas, avarias, API e histórico. Não cobre exaustivamente todas as combinações de avaria, fase e direção, nem demonstra ausência de starvation sob tráfego contínuo.
