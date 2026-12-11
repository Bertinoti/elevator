from flask import Flask, jsonify, render_template, request
from pathlib import Path

from controller.elevator import Elevator


app = Flask(__name__)
elevator = Elevator()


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
    elevator.tick()
    return jsonify(elevator.snapshot())


@app.post("/api/call")
def add_call():
    data = request.get_json(silent=True) or {}
    try:
        floor = int(data["floor"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Piso invalido"}), 400

    direction = data.get("direction")
    cabin = bool(data.get("cabin", False))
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


@app.post("/api/fault")
def set_fault():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    active = bool(data.get("active", False))
    elevator.set_fault(name, active)
    return jsonify(elevator.snapshot())


@app.post("/api/reset")
def reset():
    elevator.reset()
    return jsonify(elevator.snapshot())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
