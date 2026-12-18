"""Preview a trusted 32 KiB starter build locally in a browser."""
import argparse
import html
import io
import os
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import secrets
import re

if __package__:
    from .sdk import read_file
    from .emulation import Emulator as Native, VIDEO_SIZE, cores, inspect_rom
else:
    from sdk import read_file
    from emulation import Emulator as Native, VIDEO_SIZE, cores, inspect_rom


IDLE = 15 * 60
LIFETIME = 4 * 60 * 60
BOOT_TIMEOUT = 15
STEP_TIMEOUT = 3


def _receive(channel, size, deadline=None):
    data = bytearray()
    while len(data) < size:
        if deadline is not None:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError('Preview deadline elapsed')
            channel.settimeout(remaining)
        chunk = channel.recv(size - len(data))
        if not chunk:
            raise EOFError('Emulator disconnected')
        data.extend(chunk)
    return bytes(data)


def _worker(name, fd):
    with socket.socket(fileno=fd) as channel:
        game = Native(name, _receive(channel, 32768))
        channel.sendall(game.rate.to_bytes(4, 'little'))
        while True:
            try:
                pad = int.from_bytes(_receive(channel, 2), 'little')
            except EOFError:
                return
            frame = game.step(pad)
            channel.sendall(len(frame).to_bytes(4, 'little') + frame)


class Emulator:
    """One native core in a disposable worker. No pickle or session URL on the wire."""
    def __init__(self, name, rom):
        if name not in cores or len(rom) != 32768:
            raise ValueError('Expected a known emulator and 32 KiB ROM')
        self.info = inspect_rom(rom)
        self.process = None
        self.directory = TemporaryDirectory()
        self.channel, peer = socket.socketpair()
        try:
            with peer:
                code = ('import sys; sys.path.insert(0, sys.argv[1]); '
                        'from preview import _worker; _worker(sys.argv[2], int(sys.argv[3]))')
                self.process = subprocess.Popen(
                    [sys.executable, '-IB', '-c', code, str(Path(__file__).resolve().parent),
                     name, str(peer.fileno())], cwd=self.directory.name,
                    pass_fds=(peer.fileno(),), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            deadline = monotonic() + BOOT_TIMEOUT
            self.channel.settimeout(BOOT_TIMEOUT)
            self.channel.sendall(rom)
            self.rate = int.from_bytes(_receive(self.channel, 4, deadline), 'little')
            if not 8000 <= self.rate <= 96000:
                raise RuntimeError('Invalid preview audio rate')
        except BaseException as exc:
            self.close()
            if isinstance(exc, (OSError, EOFError)):
                raise RuntimeError('Preview worker failed to start within 15 seconds') from exc
            raise

    def step(self, mask):
        if type(mask) is not int or not 0 <= mask <= 4095:
            raise ValueError('Expected a 12-bit mask')
        try:
            deadline = monotonic() + STEP_TIMEOUT
            self.channel.settimeout(STEP_TIMEOUT)
            self.channel.sendall(mask.to_bytes(2, 'little'))
            size = int.from_bytes(_receive(self.channel, 4, deadline), 'little')
            if not VIDEO_SIZE <= size <= VIDEO_SIZE + 8192 or size % 4:
                raise RuntimeError('Invalid preview frame size')
            return _receive(self.channel, size, deadline)
        except (OSError, EOFError, RuntimeError) as exc:
            self.close()
            raise RuntimeError('Preview worker stopped or timed out') from exc

    def close(self):
        self.channel.close()
        if self.process is not None:
            if self.process.poll() is None:
                self.process.kill()
            self.process.wait(timeout=3)
        self.directory.cleanup()


class SessionEnded(Exception):
    pass


class Session:
    def __init__(self):
        self.start = self.last = monotonic()
        self.failed = False

    def expired(self):
        now = monotonic()
        return self.failed or now - self.last >= IDLE or now - self.start >= LIFETIME

    def check(self):
        if self.expired():
            raise SessionEnded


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


class RequestReader(io.RawIOBase):
    """Bound a whole request even if a client keeps trickling header bytes."""
    def __init__(self, connection, timeout):
        self.connection = connection
        self.deadline = monotonic() + timeout

    def readable(self):
        return True

    def readinto(self, buffer):
        remaining = self.deadline - monotonic()
        if remaining <= 0:
            raise socket.timeout('Request took too long')
        self.connection.settimeout(remaining)
        return self.connection.recv_into(buffer)


def handler_for(game, token, hostport, session=None):
    session = session or Session()
    page = page_for(game)

    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def setup(self):
            super().setup()
            if isinstance(self.connection, socket.socket):
                self.rfile.close()
                self.rfile = io.BufferedReader(RequestReader(self.connection, self.timeout))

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
            if session.expired():
                return self.send_error(410)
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
            if session.expired():
                return self.send_error(410)
            try:
                frame = game.step(pad)
            except RuntimeError:
                session.failed = True
                return self.send_error(503)
            session.last = monotonic()
            self.send(frame, 'application/octet-stream')

    return Handler


def serve(game, *, ready=None):
    try:
        _serve(game, ready)
    finally:
        if isinstance(game, Emulator):
            game.close()


def _serve(game, ready):
    session = Session()
    token = secrets.token_urlsafe()
    with HTTPServer(('127.0.0.1', 0), BaseHTTPRequestHandler) as server:
        hostport = '127.0.0.1:' + str(server.server_port)
        server.RequestHandlerClass = handler_for(game, token, hostport, session)
        server.service_actions = session.check
        url = 'http://' + hostport + '/#' + token
        if ready is None:
            print(url, flush=True)
        else:
            ready(url)
        try:
            server.serve_forever()
        except (KeyboardInterrupt, SessionEnded):
            return


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    parser.add_argument('--core', choices=cores, default='bsnes')
    args = parser.parse_args()
    try:
        game = Emulator(args.core, read_file(args.rom, 32768))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(args.core, game.info['sha256'], flush=True)
    serve(game)
