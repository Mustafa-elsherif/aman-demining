"""The planning room: the page with live campaigns, on this machine only and offline.

Standard library only. It listens on the loopback address, answers only requests addressed
to it by a local name (so a web page elsewhere cannot reach it through DNS tricks), serves
a fixed list of files, and accepts small, checked JSON.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from . import page
from .campaign import Campaign
from .route import Week
from .terrain import Terrain, load

FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/data.js": ("data.js", "text/javascript; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/relief.webp": ("relief.webp", "image/webp"),
    "/sappers-1942.webp": ("sappers-1942.webp", "image/webp"),
    "/fonts/changa.woff2": ("fonts/changa.woff2", "font/woff2"),
    "/fonts/plex-arabic.woff2": ("fonts/plex-arabic.woff2", "font/woff2"),
    "/fonts/plex-arabic-semibold.woff2": ("fonts/plex-arabic-semibold.woff2", "font/woff2"),
}
LOCAL = {"localhost", "127.0.0.1"}
LIMIT = 4096  # bytes in a request
WEEKS = 40
MOST_TEAMS = 12
FIRST_NEED = 3.0  # how much more a cell in the area needed first is worth


class Bad(ValueError):
    """The request asks for something that cannot be done."""


def _whole(ask: dict, name: str, low: int, high: int) -> int:
    v = ask.get(name)
    if isinstance(v, bool) or not isinstance(v, int) or not low <= v <= high:
        raise Bad(f"{name} must be a whole number from {low} to {high}")
    return v


class Room:
    """One campaign at a time, with the usual way of working beside it in the same world."""

    def __init__(self, t: Terrain):
        self.t, self.lock = t, threading.Lock()
        self.aman = self.usual = None

    def new(self, ask: dict) -> dict:
        seed, week = _whole(ask, "world", 0, 999_999), self._week(ask)
        self.aman = c = Campaign(self.t, seed, week=week)
        self.usual = Campaign(self.t, seed, "Follow finds", week)
        return {
            "seed": seed,
            "first_week": 0,
            **page.scene(self.t, c),
            "risk": [page.risk(c.belief)],
            "routes": [[[] for _ in range(week.teams)]],
            "alarms": [[]],
            "found": [0],
            "surveyed": [0],
            "rival_found": [0],
            "shifts": [np.zeros_like(c.world.shifts).tolist()],
        }

    def next(self, ask: dict) -> dict:
        if self.aman is None:
            raise Bad("start a campaign first")
        c = self.aman
        left = WEEKS - len(c.log.found) - 1
        if left < 0:
            raise Bad(f"the campaign is over after {WEEKS} weeks")
        c.week = self.usual.week = self._week(ask)
        did = c.step(left, weight=self._weight(ask))
        self.usual.step(left, settle=False)
        return {
            **did,
            "risk": page.risk(c.belief),
            "found": c.log.found[-1],
            "shifts": np.round(c.belief.shift_km(), 3).tolist(),
            "over": left == 0,
            "surveyed": c.log.surveyed[-1],
            "rival_found": self.usual.log.found[-1],
        }

    @staticmethod
    def _week(ask: dict) -> Week:
        return Week(teams=_whole(ask, "teams", 1, MOST_TEAMS))

    def _weight(self, ask: dict) -> np.ndarray | None:
        area = ask.get("first")
        if area is None:
            return None
        rows, cols = self.t.shape
        if not isinstance(area, list) or len(area) != 4:
            raise Bad("first must be [top, left, bottom, right] in cells")
        box = dict(zip(("top", "left", "bottom", "right"), area, strict=True))
        top, left = _whole(box, "top", 0, rows - 1), _whole(box, "left", 0, cols - 1)
        bottom, right = _whole(box, "bottom", top + 1, rows), _whole(box, "right", left + 1, cols)
        weight = np.ones(self.t.shape)
        weight[top:bottom, left:right] = FIRST_NEED
        return weight.ravel()[self.aman.belief.cells]


def page_folder() -> Path:
    """Inside the installed package, or docs/ in a source checkout."""
    here = Path(__file__).resolve()
    for folder in (here.with_name("page_files"), here.parents[2] / "docs"):
        if (folder / "index.html").is_file():
            return folder
    raise FileNotFoundError("the page's files are missing from this installation")


def handler(room: Room, folder: Path):
    files = {}
    for path, (name, kind) in FILES.items():
        raw = (folder / name).read_bytes()
        if name == "index.html":
            raw = raw.replace(b"<html ", b'<html data-live="1" ', 1)
        files[path] = (raw, kind)

    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "aman", ""

        def log_message(self, *args):
            pass

        def reply(self, code: int, raw: bytes, kind: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(raw)

        def refuse(self, code: int, why: str) -> None:
            self.close_connection = True
            self.reply(code, json.dumps({"error": why}).encode())

        def local(self) -> bool:
            name = self.headers.get("Host", "").rsplit(":", 1)[0].lower()
            origin = self.headers.get("Origin")
            own = origin is None or origin == f"http://{self.headers.get('Host')}"
            return name in LOCAL and own

        def do_GET(self):  # noqa: N802 - the name http.server calls
            if not self.local():
                return self.refuse(403, "this room answers only on this machine")
            found = files.get(self.path.split("?", 1)[0])
            return self.reply(200, *found) if found else self.refuse(404, "no such page")

        do_HEAD = do_GET  # noqa: N815

        def do_POST(self):  # noqa: N802
            if not self.local():
                return self.refuse(403, "this room answers only on this machine")
            act = {"/api/new": room.new, "/api/next": room.next}.get(self.path)
            if act is None:
                return self.refuse(404, "no such action")
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.refuse(415, "send JSON")
            size = self.headers.get("Content-Length", "")
            if not (size.isascii() and size.isdigit()) or int(size) > LIMIT:
                return self.refuse(413, "the request is too large or has no length")
            try:
                ask = json.loads(self.rfile.read(int(size)))
                if not isinstance(ask, dict):
                    raise Bad("send a JSON object")
                with room.lock:
                    answer = act(ask)
            except (ValueError, RecursionError) as error:
                why = str(error) if isinstance(error, Bad) else "that is not valid JSON"
                return self.refuse(400, why)
            return self.reply(200, json.dumps(answer, allow_nan=False).encode())

    Handler.timeout = 30  # a stalled client cannot hold a thread for ever
    return Handler


def server(port: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), handler(Room(load()), page_folder()))
