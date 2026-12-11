from __future__ import annotations

import time
from threading import RLock


class Elevator:
    FLOOR_COUNT = 3
    FLOOR_TRAVEL_SECONDS = 1.8
    DOOR_OPEN_SECONDS = 4.0
    DOOR_TRANSITION_SECONDS = 1.0

    def __init__(self) -> None:
        self.lock = RLock()
        self.reset()

    def reset(self) -> None:
        with self.lock:
            self.position = 1.0
            self.state = "PARADO"
            self.direction = 0
            self.door = "FECHADA"
            self.door_timer = 0.0
            self.move_timer = 0.0
            self.target = None
            self.cabin_calls = set()
            self.hall_calls = set()
            self.faults = {
                "motor": False,
                "overload": False,
                "door": False,
                "sensor": False,
                "emergency": False,
            }
            self.last_safety_signature = None
            self.last_safety_passed = None
            self.history = []
            self.last_tick = time.monotonic()
            self._log("Sistema iniciado")

    def call(self, floor: int, direction: str | None = None, cabin: bool = False) -> None:
        if floor < 1 or floor > self.FLOOR_COUNT:
            return

        with self.lock:
            if self.faults["emergency"]:
                self._log("Chamada rejeitada - parada de emergencia")
                return

            if cabin:
                self.cabin_calls.add(floor)
                self._log(f"Chamada da cabina: piso {floor}")
            else:
                direction_key = direction if direction in ("up", "down", "any") else "any"
                self.hall_calls.add((floor, direction_key))
                if direction_key == "up":
                    label = "subida"
                elif direction_key == "down":
                    label = "descida"
                else:
                    label = "chamada externa"
                self._log(f"Chamada no piso {floor}: {label}")

            self.last_safety_signature = None
            self.last_safety_passed = None
            if self.door in ("ABERTA", "A ABRIR"):
                self.door = "A FECHAR"
                self.door_timer = self.DOOR_TRANSITION_SECONDS
                self._log("Fecho das portas para iniciar a chamada")

            self._schedule()

    def open_door(self) -> None:
        with self.lock:
            if self.state != "PARADO":
                self._log("Decisão: abertura recusada; cabina não está parada")
                return
            if self.door != "FECHADA":
                self._log("Decisão: abertura recusada; portas não estão fechadas")
                return
            if self.faults["door"] or self.faults["emergency"]:
                self._log("Decisão: abertura recusada; circuito de segurança não está pronto")
                return
            self.door = "A ABRIR"
            self.door_timer = self.DOOR_TRANSITION_SECONDS
            self._log("Comando de abertura das portas")

    def close_door(self) -> None:
        with self.lock:
            if self.door != "FECHADA":
                self.door = "A FECHAR"
                self.door_timer = self.DOOR_TRANSITION_SECONDS
                self._log("Comando de fecho das portas")

    def set_fault(self, name: str, active: bool) -> None:
        if name not in self.faults:
            return

        with self.lock:
            if self.faults[name] == active:
                return
            self.faults[name] = active
            self.last_safety_signature = None
            self.last_safety_passed = None
            if active:
                self._log(f"Avaria ativada: {name}")
                if name == "emergency":
                    self.state = "PARADA"
                    self.direction = 0
                    if self.target is not None:
                        self._log("Paragem de emergência: movimento interrompido")
            else:
                self._log(f"Avaria desativada: {name}")

            if active and name in ("motor", "overload", "sensor", "door", "emergency"):
                if self.state == "EM MOVIMENTO" and name != "emergency":
                    self.state = "AVARIA"
                    self._log(f"Decisão: movimento interrompido por falha em {name}")
                self.move_timer = 0.0
                self.target = None
                self.direction = 0
            self._schedule()

    def tick(self) -> None:
        now = time.monotonic()
        with self.lock:
            elapsed = min(now - self.last_tick, 0.25)
            self.last_tick = now

            if self.faults["emergency"]:
                self.state = "PARADA"
                self.direction = 0
                return

            if self.state == "EM MOVIMENTO" and any(
                self.faults[name] for name in ("motor", "overload", "door", "sensor")
            ):
                self.state = "AVARIA"
                self.direction = 0
                self.target = None
                self.move_timer = 0.0
                self._log("Decisão: movimento interrompido por condição de segurança")
                return

            if self.door in ("A ABRIR", "A FECHAR"):
                self.door_timer -= elapsed
                if self.door_timer <= 0:
                    if self.door == "A ABRIR":
                        self.door = "ABERTA"
                        self.door_timer = self.DOOR_OPEN_SECONDS
                        self._log("Portas abertas")
                    else:
                        self.door = "FECHADA"
                        self._log("Portas fechadas")
                    self.door_timer = 0
                return

            if self.door == "ABERTA":
                self.door_timer -= elapsed
                if self.door_timer <= 0:
                    self.door = "A FECHAR"
                    self.door_timer = self.DOOR_TRANSITION_SECONDS
                    self._log("Fecho temporizado das portas")
                return

            if any(self.faults[name] for name in ("motor", "overload", "door", "sensor")):
                self.state = "AVARIA"
                self.direction = 0
                return

            if self.state == "EM MOVIMENTO":
                if not self.target:
                    self._schedule()
                    return

                travel = elapsed / self.FLOOR_TRAVEL_SECONDS
                self.position += travel * self.direction

                if self.direction > 0 and self.position >= self.target:
                    self.position = float(self.target)
                elif self.direction < 0 and self.position <= self.target:
                    self.position = float(self.target)

                reached_floor = round(self.position)
                reached_floor = max(1, min(self.FLOOR_COUNT, reached_floor))
                cabin_stop = reached_floor in self.cabin_calls
                hall_stop = any(
                    call_floor == reached_floor
                    for call_floor, _ in self.hall_calls
                )

                if reached_floor == self.target:
                    cabin_stop = True
                    hall_stop = True

                if cabin_stop or hall_stop:
                    if reached_floor in self.cabin_calls:
                        self.cabin_calls.remove(reached_floor)
                    self.hall_calls = {
                        call for call in self.hall_calls
                        if call[0] != reached_floor
                    }
                    self.position = float(reached_floor)
                    self.state = "PARADO"
                    self.direction = 0
                    self.target = None
                    self._log(f"Chegada ao piso {reached_floor}")
                    self._log(f"Cabina completamente parada no piso {reached_floor}")
                    self._log(f"Nivelamento confirmado no piso {reached_floor}")
                    if self.faults["door"] or self.faults["emergency"]:
                        self.state = "AVARIA" if not self.faults["emergency"] else "PARADA"
                        self._log("Decisão: abertura bloqueada pelo circuito de segurança")
                        return
                    self._log(f"Decisão: cabina parada e nivelada; abertura autorizada no piso {reached_floor}")
                    self._log("Comando de abertura das portas")
                    self.door = "A ABRIR"
                    self.door_timer = self.DOOR_TRANSITION_SECONDS
                return

            self._schedule()

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "position": self.position,
                "floor": round(self.position),
                "state": self.state,
                "direction": self.direction,
                "door": self.door,
                "doorProgress": 100 - max(0, min(100, round(
                    (self.door_timer / (self.DOOR_TRANSITION_SECONDS or 1)) * 100
                ))),
                "target": self.target,
                "cabinCalls": sorted(self.cabin_calls),
                "hallCalls": [
                    {"floor": floor, "direction": direction}
                    for floor, direction in sorted(self.hall_calls)
                ],
                "faults": dict(self.faults),
                "history": list(self.history[-50:]),
            }

    def _schedule(self) -> None:
        if self.state == "EM MOVIMENTO" or self.door != "FECHADA":
            return

        pending = set(self.cabin_calls)
        pending.update(floor for floor, _ in self.hall_calls)
        if not pending:
            if self.faults["emergency"]:
                self.state = "PARADA"
            elif any(self.faults.values()):
                self.state = "AVARIA"
            else:
                self.state = "PARADO"
            self.direction = 0
            self.target = None
            self.last_safety_signature = None
            self.last_safety_passed = None
            return

        if not self._check_safety_before_motion(pending):
            return

        current = round(self.position)
        if current in pending:
            pending.remove(current)
            self.cabin_calls.discard(current)
            self.hall_calls = {call for call in self.hall_calls if call[0] != current}
            self.state = "PARADO"
            self.target = None
            self.direction = 0
            self._log(f"Decisão: cabina já está no piso {current}; não é necessário deslocamento")
            self._log(f"Chegada ao piso {current}")
            self._log(f"Cabina completamente parada no piso {current}")
            self._log(f"Nivelamento confirmado no piso {current}")
            self._log(f"Decisão: cabina parada e nivelada; abertura autorizada no piso {current}")
            self._log("Comando de abertura das portas")
            self.door = "A ABRIR"
            self.door_timer = self.DOOR_TRANSITION_SECONDS
            return

        floors = sorted(pending)
        if self.direction > 0:
            above = [floor for floor in floors if floor > current]
            target = above[0] if above else floors[-1]
        elif self.direction < 0:
            below = [floor for floor in floors if floor < current]
            target = below[-1] if below else floors[0]
        else:
            target = min(floors, key=lambda floor: (abs(floor - current), floor))

        self.target = target
        self.direction = 1 if target > current else -1
        self.state = "EM MOVIMENTO"
        self.move_timer = abs(target - current) * self.FLOOR_TRAVEL_SECONDS
        self._log(f"Decisão: verificações de segurança aprovadas; marcha autorizada para o piso {target}")
        self._log(f"Movimento {('subida' if self.direction > 0 else 'descida')} para o piso {target}")

    def _check_safety_before_motion(self, pending: set[int]) -> bool:
        signature = (
            tuple(sorted(pending)),
            round(self.position, 3),
            self.door,
            tuple(sorted(self.faults.items())),
        )
        if signature == self.last_safety_signature:
            return bool(self.last_safety_passed)
        self.last_safety_signature = signature
        self.last_safety_passed = False

        checks = (
            (
                not self.faults["emergency"],
                "Verificação OK: paragem de emergência libertada",
                "Verificação falhou: paragem de emergência ativa",
            ),
            (
                self.door == "FECHADA" and not self.faults["door"],
                "Verificação OK: encravamentos das portas confirmados",
                "Verificação falhou: encravamentos das portas",
            ),
            (
                not self.faults["sensor"]
                and abs(self.position - round(self.position)) < 0.001,
                f"Verificação OK: posição confirmada no piso {round(self.position)}",
                "Verificação falhou: posição da cabina não confirmada",
            ),
            (
                not self.faults["overload"],
                "Verificação OK: carga dentro do limite",
                "Verificação falhou: sobrecarga detetada",
            ),
            (
                not self.faults["motor"],
                "Verificação OK: motor e variador prontos",
                "Verificação falhou: motor ou variador indisponível",
            ),
        )

        for passed, success_message, failure_message in checks:
            self._log(success_message if passed else failure_message)
            if not passed:
                self.state = "PARADA" if self.faults["emergency"] else "AVARIA"
                self.direction = 0
                self.target = None
                self._log("Decisão: marcha bloqueada por uma condição de segurança")
                return False
        self.last_safety_passed = True
        return True

    def _continue_movement(self) -> None:
        if not self.target:
            self._schedule()
            return

        current = round(self.position)
        if self.target == current:
            self.state = "PARADO"
            self.direction = 0
            self.target = None
            return

        self.move_timer = self.FLOOR_TRAVEL_SECONDS

    def _log(self, message: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.history.append({"time": stamp, "message": message})
