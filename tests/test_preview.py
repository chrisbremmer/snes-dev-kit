"""Exercise real HTTP parsing without binding any sockets."""
from io import BytesIO
from unittest import TestCase
from unittest.mock import Mock, patch

from tools.preview import handler_for, page_for, serve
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

    def test_extended_chord(self):
        headers = {'Content-Length': '2', 'X-Pad': 'snes12'}
        self.assertTrue(self.request(body=b'\x81\x0d', **headers).endswith(b'frame'))
        self.game.step.assert_called_once_with(0xd81)

    def test_extended_input_guards(self):
        for change in [{'X-Pad': None}, {'X-Pad': 'other'}, {'X-Session': None},
                       {'Content-Length': '1'}, {'extra': 'X-Pad: snes12\r\n'},
                       {'extra': 'Content-Length: 2\r\n'}, {'body': b'x'},
                       {'body': b'\xff\x10'}, {'body': b'\x01\x00'}, {'Origin': None}]:
            fields = {'X-Pad': 'snes12', 'Content-Length': '2', 'body': b'\x00\x01', **change}
            with self.subTest(change=change):
                self.assertTrue(self.request(**fields).startswith(b'HTTP/1.0 4'))
        self.game.step.assert_not_called()

    def test_project_text_is_inert_and_rendered_once(self):
        self.game.info["project"] = {"title": "GAME_MOVEMENT <script>",
                                     "objective": "<img> DIGEST", "controls": "<input>"}
        page = page_for(self.game).decode()
        self.assertIn("GAME_MOVEMENT &lt;script&gt;", page)
        self.assertIn("&lt;img&gt; DIGEST", page)
        self.assertIn("&lt;input&gt;", page)
        self.game.info["reopened"] = True
        page = page_for(self.game).decode()
        self.assertIn("Last tested build", page)
        self.assertNotIn("&lt;img&gt;", page)

    def test_starter_labels(self):
        self.game.info['sha256'] = '0123456789abcdef' * 4
        for title, display, movement in [('REEF RUN', 'Reef Run', 'Swim'),
                                         ('ORBIT DROP', 'Orbit Drop', 'Move')]:
            self.game.info['title'] = title
            page = page_for(self.game).decode()
            self.assertIn(f'<title>{display} · Local SNES</title>', page)
            self.assertIn('SNES / 0123456789ab', page)
            self.assertIn(movement, page)

    @patch('tools.preview.HTTPServer')
    @patch('tools.preview.secrets.token_urlsafe', return_value='test-token')
    @patch('builtins.print')
    def test_ready_and_shutdown(self, output, token, factory):
        server = factory.return_value.__enter__.return_value
        server.server_port = 4321
        server.serve_forever.side_effect = KeyboardInterrupt
        url = 'http://127.0.0.1:4321/#test-token'
        ready = Mock()
        serve(self.game, ready=ready)
        ready.assert_called_once_with(url)
        output.assert_not_called()
        server.serve_forever.assert_called_once_with()
        factory.return_value.__exit__.assert_called_once_with(None, None, None)
        serve(self.game)
        output.assert_called_once_with(url, flush=True)

    @patch('tools.preview.HTTPServer')
    def test_ready_failure_releases_listener(self, factory):
        with self.assertRaisesRegex(RuntimeError, 'cancel'):
            serve(self.game, ready=Mock(side_effect=RuntimeError('cancel')))
        factory.return_value.__enter__.return_value.serve_forever.assert_not_called()
        factory.return_value.__exit__.assert_called_once()

    def test_reject_invalid_native_inputs(self):
        with self.assertRaises(ValueError):
            Emulator('bsnes', b'x')
        with self.assertRaises(ValueError):
            png(b'')
        for value in (True, -1, 4096):
            with self.assertRaises(ValueError):
                Emulator.step(None, value)
