"""Exercise real HTTP parsing without binding any sockets."""
from io import BytesIO
from unittest import TestCase
from unittest.mock import Mock

from tools.preview import handler_for
from tools.emulation import Emulator, png


class PreviewTests(TestCase):
    def setUp(self):
        self.game = Mock(rate=32041, info={'title': '<script>RATE', 'sha256': 'f' * 64})
        self.game.step.return_value = b'frame'
        self.handler = handler_for(self.game, 'private', '127.0.0.1:1234')

    def request(self, method='POST', path='/', extra='', body=b'x', **headers):
        fields = {'Host': '127.0.0.1:1234', 'Origin': 'http://127.0.0.1:1234',
                  'Content-Length': '1', 'X-Session': 'private', **headers}
        raw = f'{method} {path} HTTP/1.1\r\n'
        raw += ''.join(f'{k}: {v}\r\n' for k, v in fields.items() if v is not None)
        conn = Mock()
        conn.makefile.return_value = BytesIO((raw + extra + '\r\n').encode() + body)
        self.handler(conn, ('127.0.0.1', 12345), None)
        return b''.join(call.args[0] for call in conn.sendall.call_args_list)

    def test_invalid_requests_cannot_advance_game(self):
        for fields in [{'Host': 'other'}, {'Origin': None}, {'Origin': 'https://other'},
                       {'X-Session': 'wrong'}, {'X-Session': None}, {'Content-Length': '9'},
                       {'Transfer-Encoding': 'chunked'}, {'extra': 'Host: other\r\n'},
                       {'path': '/build'}, {'body': b''}]:
            with self.subTest(fields=fields):
                self.assertTrue(self.request(**fields).startswith(b'HTTP/1.0 4'))
        self.game.step.assert_not_called()

    def test_authorized_input_and_escaped_title(self):
        page = self.request(method='GET')
        self.assertIn(b'&lt;script&gt;RATE', page)
        self.assertNotIn(b'private', page)
        self.assertTrue(self.request(body=b'\x80').endswith(b'frame'))
        self.game.step.assert_called_once_with(128)

    def test_reject_invalid_native_inputs(self):
        with self.assertRaises(ValueError):
            Emulator('bsnes', b'x')
        with self.assertRaises(ValueError):
            png(b'')
        for value in (True, -1, 256):
            with self.assertRaises(ValueError):
                Emulator.step(None, value)
