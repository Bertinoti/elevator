from __future__ import annotations

import time
from collections import deque
from threading import RLock


class Elevator:
    FLOOR_COUNT = 3
    FLOOR_TRAVEL_SECONDS = 1.8
    DOOR_OPEN_SECONDS = 4.0
    DOOR_TRANSITION_SECONDS = 1.0
    DOOR_OPENING_SECONDS = DOOR_TRANSITION_SECONDS
    DOOR_CLOSING_SECONDS = DOOR_TRANSITION_SECONDS
    HISTORY_LIMIT = 500

    def __init__(self) -> None:
        self.lock = RLock()
        self.faults = {name: False for name in ('motor', 'overload', 'door', 'sensor', 'emergency')}
        self._initialize()

    def _initialize(self) -> None:
        with self.lock:
            self.position = 1.0
            self.state = "PARADO"
            self.direction = 0
            self.service_direction = 0
            self.door = "FECHADA"
            self.door_timer = 0.0
            self.move_timer = 0.0
            self.target = None
            self.cabin_calls = set()
            self.hall_calls = set()
            self.fault_latched = False
            self.resume_required = False
            self.referencing = False
            self.obstacle = False
            self.last_confirmed_floor = 1
            self.last_safety_signature = None
            self.last_safety_passed = None
            self.history = deque(maxlen=self.HISTORY_LIMIT)
            self.event_sequence = 0
            self.last_tick = time.monotonic()
            self._log("Sistema iniciado")

    def reset(self) -> None:
        """Acknowledge cleared faults without changing position or sensor inputs."""
        with self.lock:
            if any(self.faults.values()):
                self._log("Decisão: marcha bloqueada por uma condição de segurança")
                return
            self.resume_required = self.fault_latched and bool(self.cabin_calls or self.hall_calls)
            self.fault_latched = False
            self.state = "PARADO"
            self.direction = 0
            self.service_direction = 0
            self.target = None
            self.referencing = False
            self.last_safety_signature = None
            self.last_safety_passed = None

    def call(self, floor: int, direction: str | None = None, cabin: bool = False) -> None:
        if floor < 1 or floor > self.FLOOR_COUNT:
            return

        with self.lock:
            if self.faults["emergency"]:
                self._log("Chamada rejeitada - parada de emergencia")
                return

            resuming = self.resume_required and not self.fault_latched and not self.referencing
            if resuming:
                self.resume_required = False
            if cabin:
                if floor in self.cabin_calls:
                    if resuming:
                        self._schedule()
                    return
                self.cabin_calls.add(floor)
                self._log(f"Chamada da cabina: piso {floor}")
            else:
                direction_key = direction if direction in ("up", "down", "any") else "any"
                if (floor, direction_key) in self.hall_calls:
                    if resuming:
                        self._schedule()
                    return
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
            if self.state == 'EM MOVIMENTO' and not self.referencing and self.target is not None and (floor - self.target) * self.direction > 0:
                self.target = floor
            if self.door in ("ABERTA", "A ABRIR") and not self.obstacle:
                self.door = "A FECHAR"
                self.door_timer = self.DOOR_CLOSING_SECONDS
                self._log("Fecho das portas para iniciar a chamada")

            self._schedule()

    def open_door(self) -> None:
        with self.lock:
            if self.state != "PARADO":
                self._log("Decisão: abertura recusada; cabina não está parada")
                return
            if self.fault_latched or self.faults['sensor'] or abs(self.position - round(self.position)) > 0.001 or not 1 <= round(self.position) <= self.FLOOR_COUNT:
                self._log("Decisão: abertura recusada; circuito de segurança não está pronto")
                return
            if self.door == "ABERTA":
                self.door_timer = self.DOOR_OPEN_SECONDS
                return
            if self.door == "A ABRIR":
                return
            if self.faults["door"] or self.faults["emergency"]:
                self._log("Decisão: abertura recusada; circuito de segurança não está pronto")
                return
            self.door = "A ABRIR"
            self.door_timer = self.DOOR_OPENING_SECONDS
            self._log("Comando de abertura das portas")

    def close_door(self) -> None:
        with self.lock:
            if not self.obstacle and self.state == 'PARADO' and self.door in ('ABERTA', 'A ABRIR'):
                self.door = "A FECHAR"
                self.door_timer = self.DOOR_CLOSING_SECONDS
                self._log("Comando de fecho das portas")

    def set_obstacle(self, active: bool) -> None:
        with self.lock:
            if self.obstacle == active:
                return
            self.obstacle = active
            if active and self.door == 'A FECHAR' and self.state == 'PARADO' and not self.fault_latched:
                self.door = 'A ABRIR'
                self.door_timer = self.DOOR_OPENING_SECONDS
                self._log('Comando de abertura das portas')

    def reference(self) -> bool:
        """Explicitly return to the last confirmed floor without opening doors."""
        with self.lock:
            if (self.state == 'EM MOVIMENTO' or self.fault_latched or any(self.faults.values())
                    or self.door != 'FECHADA' or self.obstacle
                    or abs(self.position - round(self.position)) <= 0.001):
                return False
            self.target = self.last_confirmed_floor
            self.direction = 1 if self.target > self.position else -1
            self.service_direction = 0
            self.state = 'EM MOVIMENTO'
            self.referencing = True
            self.resume_required = True
            self._log('Referenciação virtual iniciada')
            return True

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
                self.fault_latched = True
                self._log(f"Avaria ativada: {name}", fault_code=name)
                if name == "emergency":
                    self.state = "PARADA"
                    self.direction = 0
                    if self.target is not None:
                        self._log("Paragem de emergência: movimento interrompido")
            else:
                self._log(f"Avaria desativada: {name}", fault_code=name)

            if active and name in ("motor", "overload", "sensor", "door", "emergency"):
                if self.state == "EM MOVIMENTO" and name != "emergency":
                    self.state = "AVARIA"
                    self._log(f"Decisão: movimento interrompido por falha em {name}")
                self.move_timer = 0.0
                self.referencing = False
                self.target = None
                self.direction = 0
            self._schedule()

    def tick(self, elapsed: float | None = None) -> None:
        now = time.monotonic()
        with self.lock:
            elapsed = max(0.0, now - self.last_tick) if elapsed is None else max(0.0, elapsed)
            self.last_tick = now

            if self.faults["emergency"]:
                self.state = "PARADA"
                self.direction = 0
                return

            if self.fault_latched:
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

            if self.door == 'A FECHAR' and self.obstacle:
                self.door = 'A ABRIR'
                self.door_timer = self.DOOR_OPENING_SECONDS
                self._log('Comando de abertura das portas')

            if self.door in ("A ABRIR", "A FECHAR"):
                self.door_timer -= elapsed
                if self.door_timer <= 0:
                    if self.door == "A ABRIR":
                        self.door = "ABERTA"
                        self.door_timer = self.DOOR_OPEN_SECONDS
                        self._log("Portas abertas")
                    else:
                        self.door = "FECHADA"
                        self.door_timer = 0
                        self._log("Portas fechadas")
                return

            if self.door == "ABERTA":
                if self.obstacle:
                    self.door_timer = self.DOOR_OPEN_SECONDS
                    return
                self.door_timer -= elapsed
                if self.door_timer <= 0:
                    self.door = "A FECHAR"
                    self.door_timer = self.DOOR_CLOSING_SECONDS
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

                previous = self.position
                travel = elapsed / self.FLOOR_TRAVEL_SECONDS
                self.position += travel * self.direction

                if self.direction > 0 and self.position >= self.target:
                    self.position = float(self.target)
                elif self.direction < 0 and self.position <= self.target:
                    self.position = float(self.target)

                crossed = [floor for floor in range(1, self.FLOOR_COUNT + 1)
                           if min(previous, self.position) < floor <= max(previous, self.position)] if self.direction > 0 else [floor for floor in range(self.FLOOR_COUNT, 0, -1) if self.position <= floor < previous]
                if self.referencing:
                    if self.target in crossed:
                        self.position = float(self.target)
                        self.state = 'PARADO'
                        self.direction = 0
                        self.target = None
                        self.referencing = False
                        self._log('Referenciação virtual concluída')
                    return
                travel_direction = self.direction
                reached_floor = next((floor for floor in crossed if self._should_stop(floor, travel_direction)), None)
                if reached_floor is None:
                    return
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
                    self._serve_hall_calls(reached_floor, travel_direction)
                    self.position = float(reached_floor)
                    self.last_confirmed_floor = reached_floor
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
                    self.door_timer = self.DOOR_OPENING_SECONDS
                return

            self._schedule()

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "position": self.position,
                "floor": self.last_confirmed_floor,
                "state": self.state,
                "direction": self.direction,
                "door": self.door,
                "doorProgress": self._door_progress(),
                "target": self.target,
                "cabinCalls": sorted(self.cabin_calls),
                "hallCalls": [
                    {"floor": floor, "direction": direction}
                    for floor, direction in sorted(self.hall_calls)
                ],
                "faults": dict(self.faults),
                "obstacle": self.obstacle,
                "faultLatched": self.fault_latched,
                "resumeRequired": self.resume_required,
                "referencing": self.referencing,
                "doorLocked": self.door == 'FECHADA' and not self.faults['door'],
                "levelled": self.state != 'EM MOVIMENTO' and not self.faults['sensor'] and abs(self.position - round(self.position)) <= 0.001,
                "motorRunning": self.state == 'EM MOVIMENTO',
                "history": list(self.history),
            }

    def _schedule(self) -> None:
        if self.resume_required:
            return
        if self.fault_latched:
            pending = set(self.cabin_calls) | {floor for floor, _ in self.hall_calls}
            if pending and any(self.faults.values()):
                self._check_safety_before_motion(pending)
            self.state = "PARADA" if self.faults['emergency'] else "AVARIA"
            return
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
            self.service_direction = 0
            self.target = None
            self.last_safety_signature = None
            self.last_safety_passed = None
            return

        if not self._check_safety_before_motion(pending):
            return

        current = round(self.position)
        if current in pending and (not self.service_direction or self._should_stop(current, self.service_direction)):
            pending.remove(current)
            self.cabin_calls.discard(current)
            self._serve_hall_calls(current, self.service_direction)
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
            self.door_timer = self.DOOR_OPENING_SECONDS
            return

        floors = sorted(pending)
        if self.service_direction > 0:
            above = [floor for floor in floors if floor > current]
            target = above[-1] if above else floors[-1]
        elif self.service_direction < 0:
            below = [floor for floor in floors if floor < current]
            target = below[0] if below else floors[0]
        else:
            target = min(floors, key=lambda floor: (abs(floor - current), floor))

        self.target = target
        self.direction = 1 if target > current else -1
        self.service_direction = self.direction
        self.state = "EM MOVIMENTO"
        self.move_timer = abs(target - current) * self.FLOOR_TRAVEL_SECONDS
        self._log(f"Decisão: verificações de segurança aprovadas; marcha autorizada para o piso {target}")
        self._log(f"Movimento {('subida' if self.direction > 0 else 'descida')} para o piso {target}")

    def _has_ahead(self, floor: int, direction: int) -> bool:
        floors = self.cabin_calls | {f for f, _ in self.hall_calls}
        return any((other - floor) * direction > 0 for other in floors)

    def _door_progress(self) -> int:
        if self.door == 'ABERTA':
            return 100
        if self.door == 'FECHADA':
            return 0
        duration = self.DOOR_OPENING_SECONDS if self.door == 'A ABRIR' else self.DOOR_CLOSING_SECONDS
        remaining = max(0.0, min(1.0, self.door_timer / duration))
        return round(100 * (1 - remaining if self.door == 'A ABRIR' else remaining))

    def _should_stop(self, floor: int, direction: int) -> bool:
        matching = 'up' if direction > 0 else 'down'
        return (floor in self.cabin_calls or (floor, matching) in self.hall_calls
                or (floor, 'any') in self.hall_calls
                or (any(f == floor for f, _ in self.hall_calls)
                    and not self._has_ahead(floor, direction)))

    def _serve_hall_calls(self, floor: int, direction: int) -> None:
        matching = 'up' if direction > 0 else 'down' if direction < 0 else None
        turnaround = not direction or not self._has_ahead(floor, direction)
        self.hall_calls = {call for call in self.hall_calls
                           if call[0] != floor or (not turnaround and call[1] not in (matching, 'any'))}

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

    def _log(self, message: str, fault_code: str | None = None) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.event_sequence += 1
        category = ('fault' if fault_code else 'decision' if message.startswith('Decisão:')
                    else 'safety' if message.startswith('Verificação') else 'operation')
        severity = 'warning' if fault_code and self.faults[fault_code] or 'falhou' in message or 'bloqueada' in message or 'recusada' in message else 'info'
        self.history.append({"id": self.event_sequence, "time": stamp, "message": message,
                             "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                             "state": self.state, "position": self.position,
                             "category": category, "severity": severity,
                             "faultCode": fault_code,
                             "reason": message if category == 'decision' else None})
