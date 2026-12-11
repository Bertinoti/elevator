const initialFloorInput = document.getElementById("initial-floor");
const callFloorInput = document.getElementById("call-floor");
const initialDoorInput = document.getElementById("initial-door");
const stepCounter = document.getElementById("step-counter");
const progressBar = document.getElementById("progress-bar");
const stepStatus = document.getElementById("step-status");
const stepEyebrow = document.getElementById("step-eyebrow");
const stepTitle = document.getElementById("step-title");
const stepDescription = document.getElementById("step-description");
const checkResult = document.getElementById("check-result");
const nextButton = document.getElementById("next-step");
const car = document.getElementById("mini-car");
const i18n = window.E03I18n;
let steps = [];
let currentStep = -1;

const safetyChecks = [
  {
    id: "safety-emergency",
    name: "safety_emergency_name",
    pass: "safety_emergency_pass",
    fail: "safety_emergency_fail",
  },
  {
    id: "safety-locks",
    name: "safety_locks_name",
    pass: "safety_locks_pass",
    fail: "safety_locks_fail",
  },
  {
    id: "safety-sensor",
    name: "safety_sensor_name",
    pass: "safety_sensor_pass",
    fail: "safety_sensor_fail",
  },
  {
    id: "safety-load",
    name: "safety_load_name",
    pass: "safety_load_pass",
    fail: "safety_load_fail",
  },
  {
    id: "safety-drive",
    name: "safety_drive_name",
    pass: "safety_drive_pass",
    fail: "safety_drive_fail",
  },
];

function readConfig() {
  const rawFloor = initialFloorInput.value;
  return {
    initialFloor: rawFloor === "unknown" ? null : Number(rawFloor),
    callFloor: Number(callFloorInput.value),
    doorOpen: initialDoorInput.value === "open",
    safety: Object.fromEntries(safetyChecks.map(check => [
      check.id,
      document.getElementById(check.id).checked,
    ])),
  };
}

function floorName(floor) {
  return floor === null ? i18n.t("unknown_position") : i18n.t("floor", { floor });
}

function buildSteps(config) {
  const result = [{
    eyebrow: i18n.t("step_call"),
    title: i18n.t("call_title", { floor: floorName(config.callFloor) }),
    description: i18n.t("call_description", { floor: floorName(config.initialFloor) }),
    status: i18n.t("status_call_registered"),
    floor: config.initialFloor,
    direction: "—",
  }];

  if (config.doorOpen) {
    result.push({
      eyebrow: i18n.t("step_preparation"),
      title: i18n.t("title_close_doors_for_trip"),
      description: i18n.t("description_close_doors_for_trip"),
      status: i18n.t("status_closing_doors"),
      floor: config.initialFloor,
      direction: "—",
      result: i18n.t("result_interlocks"),
    });
  } else {
    result.push({
      eyebrow: i18n.t("step_preparation"),
      title: i18n.t("title_doors_initially_closed"),
      description: i18n.t("description_doors_initially_closed"),
      status: i18n.t("status_doors_closed"),
      floor: config.initialFloor,
      direction: "—",
    });
  }

  for (let index = 0; index < safetyChecks.length; index += 1) {
    const check = safetyChecks[index];
    const passed = config.safety[check.id] && !(check.id === "safety-sensor" && config.initialFloor === null);
    result.push({
      eyebrow: i18n.t("step_safety_check", { number: index + 3 }),
      title: i18n.t(check.name),
      description: passed ? i18n.t(check.pass) : i18n.t(check.fail),
      status: passed ? i18n.t("status_check_ok") : i18n.t("status_motion_blocked"),
      floor: config.initialFloor,
      direction: "—",
      result: passed
        ? i18n.t("result_check_pass")
        : i18n.t("result_check_fail"),
      failed: !passed,
    });
    if (!passed) break;
  }

  const failed = result.some(step => step.failed);
  if (failed) return result;

  if (config.initialFloor === config.callFloor) {
    result.push({
      eyebrow: i18n.t("step_same_floor"),
      title: i18n.t("title_cabin_at_call"),
      description: i18n.t("description_cabin_at_call"),
      status: i18n.t("status_no_trip"),
      floor: config.initialFloor,
      direction: "—",
    });
  } else {
    const goingUp = config.initialFloor < config.callFloor;
    const direction = `${goingUp ? "▲ " : "▼ "}${i18n.t(goingUp ? "up" : "down")}`;
    result.push({
      eyebrow: i18n.t("step_authorize_motion"),
      title: i18n.t("title_checks_passed"),
      description: i18n.t("description_checks_passed"),
      status: i18n.t("status_motion_authorized"),
      floor: config.initialFloor,
      direction,
    });
    result.push({
      eyebrow: i18n.t("step_travel"),
      title: i18n.t("title_travel_to", { floor: config.callFloor }),
      description: i18n.t(goingUp ? "description_travel_up" : "description_travel_down"),
      status: i18n.t("status_moving"),
      floor: config.callFloor,
      direction,
      moving: true,
    });
  }

  result.push({
    eyebrow: i18n.t("step_stop"),
    title: i18n.t("title_stop_at", { floor: config.callFloor }),
    description: i18n.t("description_stop_at"),
    status: i18n.t("status_stop_confirmed"),
    floor: config.callFloor,
    direction: "—",
  });
  result.push({
    eyebrow: i18n.t("step_open_doors"),
    title: i18n.t("title_cabin_stopped_level"),
    description: i18n.t("description_open_doors"),
    status: i18n.t("status_opening_doors"),
    floor: config.callFloor,
    direction: "—",
  });
  result.push({
    eyebrow: i18n.t("step_timer"),
    title: i18n.t("title_wait_close"),
    description: i18n.t("description_wait_close"),
    status: i18n.t("status_cycle_complete"),
    floor: config.callFloor,
    direction: "—",
    complete: true,
  });
  return result;
}

function updateDiagram(step) {
  document.querySelectorAll(".mini-floor").forEach(floor => {
    floor.classList.toggle("call-floor", Number(floor.dataset.floor) === Number(callFloorInput.value));
  });
  car.classList.toggle("position-unknown", step.floor === null);
  if (step.floor !== null) {
    car.style.bottom = `${(step.floor - 1) * 33.333 + 1}%`;
  } else {
    car.style.bottom = "34%";
  }
  document.getElementById("diagram-direction").textContent = step.direction || "—";
}

function renderStep() {
  const step = steps[currentStep];
  if (!step) return;
  stepCounter.textContent = i18n.t("step_counter", { current: currentStep + 1, total: steps.length });
  progressBar.style.width = `${((currentStep + 1) / steps.length) * 100}%`;
  stepStatus.textContent = step.status;
  stepStatus.classList.toggle("blocked", Boolean(step.failed));
  stepStatus.classList.toggle("complete", Boolean(step.complete));
  stepEyebrow.textContent = step.eyebrow;
  stepTitle.textContent = step.title;
  stepDescription.textContent = step.description;
  checkResult.hidden = !step.result;
  checkResult.classList.toggle("failed", Boolean(step.failed));
  checkResult.textContent = step.result || "";
  updateDiagram(step);

  const isLast = currentStep >= steps.length - 1;
  nextButton.disabled = isLast;
  nextButton.textContent = step.failed
    ? i18n.t("blocked_sequence")
    : step.complete ? i18n.t("completed") : i18n.t("next_step");
}

function start() {
  steps = buildSteps(readConfig());
  currentStep = 0;
  renderStep();
}

function advance() {
  if (currentStep < 0 || currentStep >= steps.length - 1) return;
  currentStep += 1;
  renderStep();
}

function restart() {
  currentStep = -1;
  steps = [];
  stepCounter.textContent = i18n.t("ready_to_start");
  progressBar.style.width = "0";
  stepStatus.textContent = i18n.t("setup_status");
  stepStatus.classList.remove("blocked", "complete");
  stepEyebrow.textContent = i18n.t("sequence_heading");
  stepTitle.textContent = i18n.t("follow_cycle");
  stepDescription.textContent = i18n.t("step_help");
  checkResult.hidden = true;
  nextButton.disabled = true;
  nextButton.textContent = i18n.t("next_step");
  car.classList.remove("position-unknown");
  car.style.bottom = "1%";
  document.getElementById("diagram-direction").textContent = "—";
}

document.getElementById("start-walkthrough").addEventListener("click", start);
document.getElementById("next-step").addEventListener("click", advance);
document.getElementById("restart-walkthrough").addEventListener("click", restart);
callFloorInput.addEventListener("change", () => {
  document.querySelectorAll(".mini-floor").forEach(floor => {
    floor.classList.toggle("call-floor", Number(floor.dataset.floor) === Number(callFloorInput.value));
  });
});

document.addEventListener("e03-language-change", () => {
  if (currentStep >= 0) {
    steps = buildSteps(readConfig());
    currentStep = Math.min(currentStep, steps.length - 1);
    renderStep();
  }
});
