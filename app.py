from flask import Flask, jsonify, render_template, request
from pathlib import Path

from controller.elevator import Elevator
from controller.runtime import SimulationRuntime
from hardware.pico_serial import PicoSerial, ports


app = Flask(__name__)
elevator = Elevator()
runtime = SimulationRuntime(elevator)
hardware = PicoSerial(elevator.snapshot)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/passo-a-passo")
def walkthrough():
    return render_template("walkthrough.html")


@app.get("/manutencao")
def maintenance():
    assets = Path(app.static_folder) / "react"
    versions = {
        name: (assets / name).stat().st_mtime_ns if (assets / name).exists() else 0
        for name in ("maintenance.js", "style.css")
    }
    return render_template("maintenance.html", versions=versions)


@app.get("/api/state")
def get_state():
    return jsonify(elevator.snapshot())


@app.get('/api/hardware/status')
def hardware_status():
    return jsonify(hardware.status())


@app.get('/api/hardware/ports')
def hardware_ports():
    try:
        return jsonify({'ports': ports()})
    except OSError:
        return jsonify({'error': 'ports_unavailable'}), 503


@app.post('/api/hardware/connect')
def hardware_connect():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'invalid_request'}), 400
    try:
        hardware.connect(data.get('port'), data.get('reconnect', False))
    except ValueError:
        return jsonify({'error': 'invalid_request'}), 400
    except RuntimeError:
        return jsonify({'error': 'already_active'}), 409
    return jsonify(hardware.status()), 202


@app.post('/api/hardware/disconnect')
def hardware_disconnect():
    hardware.disconnect()
    return jsonify(hardware.status()), 202


@app.post("/api/call")
def add_call():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo JSON invalido"}), 400
    try:
        if isinstance(data.get("floor"), bool) or not isinstance(data.get("floor"), (int, str)):
            raise ValueError()
        floor = int(data["floor"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Piso invalido"}), 400

    direction = data.get("direction")
    cabin = data.get("cabin", False)
    if not 1 <= floor <= elevator.FLOOR_COUNT or type(cabin) is not bool or direction not in (None, 'up', 'down', 'any'):
        return jsonify({"error": "Chamada invalida"}), 400
    if not cabin and ((floor == 1 and direction == 'down') or (floor == elevator.FLOOR_COUNT and direction == 'up')):
        return jsonify({"error": "Direcao invalida para o piso"}), 400
    elevator.call(floor, direction=direction, cabin=cabin)
    return jsonify(elevator.snapshot())


@app.post("/api/door/open")
def open_door():
    elevator.open_door()
    return jsonify(elevator.snapshot())


@app.post("/api/door/close")
def close_door():
    elevator.close_door()
    return jsonify(elevator.snapshot())


@app.post("/api/door/obstacle")
def set_obstacle():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or type(data.get('active')) is not bool:
        return jsonify({"error": "Obstaculo invalido"}), 400
    elevator.set_obstacle(data['active'])
    return jsonify(elevator.snapshot())


@app.post("/api/fault")
def set_fault():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Corpo JSON invalido"}), 400
    name = data.get("name")
    active = data.get("active")
    if not isinstance(name, str) or name not in elevator.faults or type(active) is not bool:
        return jsonify({"error": "Avaria invalida"}), 400
    elevator.set_fault(name, active)
    return jsonify(elevator.snapshot())


@app.post("/api/reset")
def reset():
    elevator.reset()
    return jsonify(elevator.snapshot())


@app.post("/api/reference")
def reference():
    if not elevator.reference():
        return jsonify({"error": "Referenciacao indisponivel"}), 409
    return jsonify(elevator.snapshot())


if __name__ == "__main__":
    runtime.start()
    try:
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
    finally:
        hardware.stop()
        runtime.stop()
