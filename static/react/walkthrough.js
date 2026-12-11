import{c as r,R as t,r as o}from"./assets/client-4HczUP6J.js";const l=`\uFEFF<!doctype html>\r
<html lang="pt">\r
<head>\r
  <meta charset="utf-8">\r
  <meta name="viewport" content="width=device-width, initial-scale=1">\r
  <title>E03 - Guia passo a passo</title>\r
  <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">\r
  <link rel="stylesheet" href="{{ url_for('static', filename='css/walkthrough.css') }}">\r
</head>\r
<body data-page-title="page_walkthrough">\r
  <header class="topbar">\r
    <div>\r
      <p class="eyebrow" data-i18n="learning_mode">MODO DE APRENDIZAGEM E03</p>\r
      <h1 data-i18n="walkthrough_title">Como funciona uma viagem</h1>\r
    </div>\r
    <a class="header-link" href="{{ url_for('index') }}" data-i18n="simulator_link">Voltar ao simulador</a>\r
    <nav class="language-switch" role="group" data-i18n-aria="language_selector">\r
      <button type="button" data-language="pt" aria-pressed="true">PT</button>\r
      <button type="button" data-language="en" aria-pressed="false">EN</button>\r
      <button type="button" data-language="es" aria-pressed="false">ES</button>\r
    </nav>\r
  </header>\r
\r
  <main class="learning-page">\r
    <section class="panel setup-panel">\r
      <div>\r
        <p class="eyebrow" data-i18n="configure_scenario">CONFIGURAR CENÁRIO</p>\r
        <h2 data-i18n="where_cabin">Onde está a cabina?</h2>\r
        <p class="muted" data-i18n="scenario_help">Escolhe a posição inicial e o piso onde alguém chama o elevador.</p>\r
      </div>\r
\r
      <div class="setup-fields">\r
        <label>\r
          <span data-i18n="initial_cabin_position">Posição inicial da cabina</span>\r
          <select id="initial-floor">\r
            <option value="1" data-i18n="floor_1">Piso 1</option>\r
            <option value="2" data-i18n="floor_2">Piso 2</option>\r
            <option value="3" data-i18n="floor_3">Piso 3</option>\r
            <option value="unknown" data-i18n="unknown_position">Entre pisos / posição desconhecida</option>\r
          </select>\r
        </label>\r
        <label>\r
          <span data-i18n="call_floor_label">Piso da chamada</span>\r
          <select id="call-floor">\r
            <option value="1" data-i18n="floor_1">Piso 1</option>\r
            <option value="2" data-i18n="floor_2">Piso 2</option>\r
            <option value="3" data-i18n="floor_3">Piso 3</option>\r
          </select>\r
        </label>\r
        <label>\r
          <span data-i18n="initial_door_state">Estado inicial das portas</span>\r
          <select id="initial-door">\r
            <option value="closed" data-i18n="closed">Fechadas</option>\r
            <option value="open" data-i18n="opened">Abertas</option>\r
          </select>\r
        </label>\r
      </div>\r
\r
      <fieldset class="safety-options">\r
        <legend data-i18n="safety_conditions">Condições de segurança para esta simulação</legend>\r
        <label><input type="checkbox" id="safety-emergency" checked> <span data-i18n="emergency_released">Paragem de emergência libertada</span></label>\r
        <label><input type="checkbox" id="safety-locks" checked> <span data-i18n="door_interlocks">Encravamentos das portas confirmados</span></label>\r
        <label><input type="checkbox" id="safety-sensor" checked> <span data-i18n="sensor_confirms">Sensor confirma a posição da cabina</span></label>\r
        <label><input type="checkbox" id="safety-load" checked> <span data-i18n="load_within_limit">Carga dentro do limite</span></label>\r
        <label><input type="checkbox" id="safety-drive" checked> <span data-i18n="drive_ready">Motor/variador pronto e sem avaria</span></label>\r
      </fieldset>\r
\r
      <button class="start-walkthrough" id="start-walkthrough" data-i18n="start_sequence">Iniciar sequência</button>\r
    </section>\r
\r
    <section class="walkthrough-layout">\r
      <aside class="panel diagram-panel">\r
        <div class="diagram-heading">\r
          <div>\r
            <p class="eyebrow" data-i18n="floor_diagram">ESQUEMA DE PISOS</p>\r
            <h2 data-i18n="position_and_call">Posição e chamada</h2>\r
          </div>\r
          <span id="diagram-direction" class="direction-badge">—</span>\r
        </div>\r
        <div class="mini-shaft" id="mini-shaft">\r
          <div class="mini-floor" data-floor="3"><span data-i18n="floor_3">PISO 3</span><i></i></div>\r
          <div class="mini-floor" data-floor="2"><span data-i18n="floor_2">PISO 2</span><i></i></div>\r
          <div class="mini-floor" data-floor="1"><span data-i18n="floor_1">PISO 1</span><i></i></div>\r
          <div class="mini-car" id="mini-car" data-i18n="car_label">CABINA</div>\r
        </div>\r
        <div class="diagram-legend">\r
          <span><i class="legend-car"></i> <span data-i18n="cabin">Cabina</span></span>\r
          <span><i class="legend-call"></i> <span data-i18n="called_floor">Piso chamado</span></span>\r
        </div>\r
      </aside>\r
\r
      <section class="panel step-panel" aria-live="polite">\r
        <div class="step-progress">\r
          <span id="step-counter" data-i18n="ready_to_start">Pronto para começar</span>\r
          <div class="progress-track"><div id="progress-bar"></div></div>\r
        </div>\r
        <div class="step-status" id="step-status" data-i18n="setup_status">CONFIGURA O CENÁRIO</div>\r
        <p class="eyebrow" id="step-eyebrow" data-i18n="sequence_heading">SEQUÊNCIA DE FUNCIONAMENTO</p>\r
        <h2 id="step-title" data-i18n="follow_cycle">Acompanhe o ciclo da chamada</h2>\r
        <p class="step-description" id="step-description">\r
          <span data-i18n="step_help">Cada clique mostra uma etapa e explica o que a central de manobra verifica ou comanda.</span>\r
        </p>\r
        <div class="check-result" id="check-result" hidden></div>\r
        <div class="step-actions">\r
          <button class="secondary-button" id="restart-walkthrough" data-i18n="restart">Reiniciar</button>\r
          <button class="next-button" id="next-step" disabled data-i18n="next_step">Próximo passo</button>\r
        </div>\r
      </section>\r
    </section>\r
\r
    <p class="learning-note">\r
      <strong data-i18n="safety_note_title">Nota de segurança:</strong>\r
      <span data-i18n="safety_note">este é um modelo educativo simplificado. Não substitui dispositivos certificados, esquemas elétricos, normas aplicáveis nem a avaliação de um técnico. Num elevador real, o movimento depende de circuitos de segurança e encravamentos físicos.</span>\r
    </p>\r
  </main>\r
  <script src="{{ url_for('static', filename='js/i18n.js') }}"><\/script>\r
  <script src="{{ url_for('static', filename='js/walkthrough.js') }}"><\/script>\r
</body>\r
</html>\r
\r
`;function d(){o.useEffect(()=>{const n=["/static/js/i18n.js","/static/js/walkthrough.js"];let e=0;function i(){if(e===n.length)return;const a=document.createElement("script");a.src=n[e++],a.onload=i,document.body.appendChild(a)}i()},[]);const s=l.split('<body data-page-title="page_walkthrough">')[1].split("  <script src=")[0];return t.createElement("div",{dangerouslySetInnerHTML:{__html:s.replaceAll("{{ url_for('index') }}","/")}})}r.createRoot(document.getElementById("root")).render(t.createElement(d,null));
