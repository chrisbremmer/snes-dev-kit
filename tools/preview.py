"""Preview a trusted 32 KiB starter build locally in a browser."""
import argparse
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import re

if __package__:
    from .emulation import Emulator, cores
else:
    from emulation import Emulator, cores


def page_for(game):
    info = game.info
    title = info['title']
    display, movement = {
        'ORBIT DROP': ('Orbit Drop', '← → Move'),
        'REEF RUN': ('Reef Run', '↑ ↓ ← → Swim'),
    }.get(title, (title, 'D-pad · Arrows'))
    page = Path(__file__).with_name('play.html').read_text()
    project = info.get("project")
    if project:
        display = project["title"]
    details = ""
    if project and not info.get("reopened"):
        details = "<p>" + html.escape(project["objective"]) + "</p>"
        movement = project["controls"]
    if info.get("reopened"):
        details = "<p>Last tested build · " + html.escape(title) + "</p>"
    fields = {"RATE": str(game.rate), "DIGEST": info["sha256"][:12],
              "GAME_TITLE": html.escape(display), "GAME_MOVEMENT": html.escape(movement),
              "GAME_DETAILS": details}
    return re.sub("|".join(fields), lambda match: fields[match.group()], page).encode()


def handler_for(game, token, hostport):
    page = page_for(game)

    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def log_message(self, *args):
            pass

        def send(self, data, mime):
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def matches(self, key, value):
            return self.headers.get_all(key) == [value]

        def do_GET(self):
            if self.path != '/' or not self.matches('Host', hostport):
                return self.send_error(404)
            self.send(page, 'text/html; charset=utf-8')

        def do_POST(self):
            extended = self.matches('X-Pad', 'snes12')
            size = 2 if extended else 1
            if (self.path != '/' or not self.matches('Host', hostport)
                    or not self.matches('Origin', 'http://' + hostport)
                    or not self.matches('X-Session', token)
                    or ('X-Pad' in self.headers and not extended)
                    or not self.matches('Content-Length', str(size))
                    or 'Transfer-Encoding' in self.headers):
                return self.send_error(403)
            body = self.rfile.read(size)
            pad = int.from_bytes(body, 'little')
            if len(body) != size or (extended and not 256 <= pad <= 4095):
                return self.send_error(400)
            self.send(game.step(pad), 'application/octet-stream')

    return Handler


def serve(game, *, ready=None):
    """Report the private URL once after binding, then serve until Ctrl-C."""
    token = secrets.token_urlsafe()
    with HTTPServer(('127.0.0.1', 0), BaseHTTPRequestHandler) as server:
        hostport = '127.0.0.1:' + str(server.server_port)
        server.RequestHandlerClass = handler_for(game, token, hostport)
        url = 'http://' + hostport + '/#' + token
        if ready is None:
            print(url, flush=True)
        else:
            ready(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('--core', choices=cores, default='bsnes')
    args = parser.parse_args()
    if args.rom.is_symlink() or not args.rom.is_file():
        parser.error('Choose a regular trusted ROM file')
    with args.rom.open('rb') as f:
        game = Emulator(args.core, f.read(32769))
    print(args.core, game.info['sha256'], flush=True)
    serve(game)
