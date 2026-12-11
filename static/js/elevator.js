const stateUrl = "/api/state";
const i18n = window.E03I18n;
let lastState = null;

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

function setText(id, text) {
  document.getElementById(id).textContent = text;
}

function render(state) {
  lastState = state;
  setText("floor-display", state.floor);
  setText("direction-display", state.direction > 0 ? "▲" : state.direction < 0 ? "▼" : "—");
  setText("state-chip", i18n.translateState(state.state));
  setText("central-state", i18n.translateState(state.state));
  setText("position-state", state.position.toFixed(2));
  setText("door-status", i18n.translateState(state.door));
  setText("target-status", state.target ?? "—");
  setText("travel-status", state.direction > 0
    ? i18n.t("up")
    : state.direction < 0 ? i18n.t("down") : i18n.t("stopped"));
  setText("cabin-calls", state.cabinCalls.length ? state.cabinCalls.join(", ") : i18n.t("none"));

  const hallLabels = state.hallCalls.map(call =>
    `${i18n.t("floor", { floor: call.floor })}${call.direction === "up" ? " ↑" : call.direction === "down" ? " ↓" : ""}`
  );
  setText("hall-calls", hallLabels.length ? hallLabels.join(", ") : i18n.t("none"));

  const car = document.getElementById("elevator-car");
  car.style.bottom = `${(state.position - 1) * 33.333 + 1}%`;
  car.classList.toggle("open", state.door === "ABERTA" || state.door === "A ABRIR");

  document.querySelectorAll(".cabine-buttons button").forEach(button => {
    button.classList.toggle("active", state.cabinCalls.includes(Number(button.dataset.floor)));
  });
  document.querySelectorAll(".hall-call-button").forEach(button => {
    button.classList.toggle("active", state.hallCalls.some(call =>
      call.floor === Number(button.dataset.floor)
    ));
  });

  document.querySelectorAll("[data-fault]").forEach(control => {
    if (control.type === "checkbox") {
      control.checked = Boolean(state.faults[control.dataset.fault]);
    }
  });

  const emergencyActive = Boolean(state.faults.emergency);
  document.getElementById("emergency-button").classList.toggle("active", emergencyActive);
  const faultCount = Object.values(state.faults).filter(Boolean).length;
  setText("system-status", faultCount ? i18n.t("system_fault") : i18n.t("system_ok"));
  document.querySelector(".status-dot").style.background = faultCount ? "var(--red)" : "var(--green)";
  document.querySelector(".status-dot").style.boxShadow = faultCount
    ? "0 0 12px var(--red)"
    : "0 0 12px var(--green)";

  const history = document.getElementById("history-list");
  history.replaceChildren(...state.history.map(item => {
    const entry = document.createElement("li");
    const time = document.createElement("time");
    time.textContent = item.time;
    entry.append(time, document.createTextNode(i18n.translateHistory(item.message)));
    return entry;
  }));
}

async function refresh() {
  try {
    const state = await api(stateUrl);
    render(state);
  } catch (error) {
    setText("system-status", i18n.t("no_communication"));
  }
}

document.querySelectorAll(".tab").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tab, .tab-content").forEach(element => element.classList.remove("active"));
    button.classList.add("active");
    document.getElementById(`tab-${button.dataset.tab}`).classList.add("active");
  });
});

document.querySelectorAll(".cabine-buttons button").forEach(button => {
  button.addEventListener("click", () => api("/api/call", {
    method: "POST",
    body: JSON.stringify({ floor: Number(button.dataset.floor), cabin: true }),
  }).then(render));
});

document.querySelectorAll(".hall-call-button").forEach(button => {
  button.addEventListener("click", () => api("/api/call", {
    method: "POST",
    body: JSON.stringify({
      floor: Number(button.dataset.floor),
      cabin: false,
    }),
  }).then(render));
});

document.getElementById("door-open").addEventListener("click", () =>
  api("/api/door/open", { method: "POST" }).then(render)
);
document.getElementById("door-close").addEventListener("click", () =>
  api("/api/door/close", { method: "POST" }).then(render)
);

document.querySelectorAll(".fault-grid input").forEach(input => {
  input.addEventListener("change", () => api("/api/fault", {
    method: "POST",
    body: JSON.stringify({ name: input.dataset.fault, active: input.checked }),
  }).then(render));
});

document.querySelectorAll("#emergency-button").forEach(button => {
  button.addEventListener("click", () => api("/api/fault", {
    method: "POST",
    body: JSON.stringify({
      name: "emergency",
      active: !Boolean(lastState?.faults.emergency),
    }),
  }).then(render));
});

document.getElementById("reset-button").addEventListener("click", () =>
  api("/api/reset", { method: "POST" }).then(render)
);

refresh();
setInterval(refresh, 400);
document.addEventListener("e03-language-change", () => {
  if (lastState) render(lastState);
});
