import unittest
from unittest.mock import patch

from app import app
from controller.elevator import Elevator


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.elevator = Elevator()
        self.patch = patch('app.elevator', self.elevator)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_pages_and_compiled_assets(self):
        for path in ('/', '/passo-a-passo', '/manutencao', '/static/react/app.js',
                     '/static/react/maintenance.js', '/static/react/walkthrough.js',
                     '/static/react/style.css'):
            with self.subTest(path=path):
                response = self.client.get(path)
                try:
                    self.assertEqual(response.status_code, 200)
                finally:
                    response.close()

    def test_commands_return_state(self):
        for path, body in (('/api/call', {'floor': 2, 'direction': 'up'}),
                           ('/api/door/obstacle', {'active': True}),
                           ('/api/fault', {'name': 'motor', 'active': True})):
            with self.subTest(path=path):
                response = self.client.post(path, json=body)
                self.assertEqual(response.status_code, 200)
                self.assertIn('position', response.get_json())
        self.assertTrue(self.client.post('/api/reset').get_json()['faults']['motor'])

    def test_state_requests_do_not_advance(self):
        self.elevator.call(3, cabin=True)
        before = self.elevator.position
        for _ in range(10):
            self.client.get('/api/state')
        self.assertEqual(self.elevator.position, before)


if __name__ == '__main__':
    unittest.main()
