import unittest
import time

from controller.elevator import Elevator


class ElevatorHistoryTests(unittest.TestCase):
    def history(self, elevator):
        return [
            item["message"]
            for item in elevator.snapshot()["history"]
        ]

    def test_safety_checks_are_logged_before_movement_authorization(self):
        elevator = Elevator()

        elevator.call(3, cabin=True)

        messages = self.history(elevator)
        expected = [
            "Verificação OK: paragem de emergência libertada",
            "Verificação OK: encravamentos das portas confirmados",
            "Verificação OK: posição confirmada no piso 1",
            "Verificação OK: carga dentro do limite",
            "Verificação OK: motor e variador prontos",
            "Decisão: verificações de segurança aprovadas; marcha autorizada para o piso 3",
            "Movimento subida para o piso 3",
        ]
        positions = [messages.index(message) for message in expected]

        self.assertEqual(positions, sorted(positions))
        self.assertEqual(elevator.snapshot()["state"], "EM MOVIMENTO")

    def test_overload_blocks_motion_and_is_not_logged_repeatedly(self):
        elevator = Elevator()
        elevator.set_fault("overload", True)

        elevator.call(3, cabin=True)
        initial_messages = self.history(elevator)

        self.assertEqual(elevator.snapshot()["state"], "AVARIA")
        self.assertIn("Verificação falhou: sobrecarga detetada", initial_messages)
        self.assertNotIn(
            "Decisão: verificações de segurança aprovadas; marcha autorizada para o piso 3",
            initial_messages,
        )

        elevator.tick()

        self.assertEqual(self.history(elevator), initial_messages)

    def test_call_at_current_floor_logs_no_travel_and_door_authorization(self):
        elevator = Elevator()

        elevator.call(1, cabin=True)

        messages = self.history(elevator)
        self.assertIn(
            "Decisão: cabina já está no piso 1; não é necessário deslocamento",
            messages,
        )
        self.assertIn("Nivelamento confirmado no piso 1", messages)
        self.assertIn(
            "Decisão: cabina parada e nivelada; abertura autorizada no piso 1",
            messages,
        )
        self.assertEqual(elevator.snapshot()["door"], "A ABRIR")
        self.assertEqual(elevator.snapshot()["state"], "PARADO")

    def test_arrival_history_records_stop_leveling_and_door_permission(self):
        elevator = Elevator()
        elevator.call(2, cabin=True)
        elevator.position = 1.99
        elevator.last_tick = time.monotonic() - 0.25

        elevator.tick()

        messages = self.history(elevator)
        expected = [
            "Chegada ao piso 2",
            "Cabina completamente parada no piso 2",
            "Nivelamento confirmado no piso 2",
            "Decisão: cabina parada e nivelada; abertura autorizada no piso 2",
        ]
        positions = [messages.index(message) for message in expected]

        self.assertEqual(positions, sorted(positions))
        self.assertEqual(elevator.snapshot()["door"], "A ABRIR")


if __name__ == "__main__":
    unittest.main()
