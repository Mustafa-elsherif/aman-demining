import http.client
import json
import threading

import pytest

from aman import serve


@pytest.fixture(scope="module")
def port():
    room = serve.server(0)
    threading.Thread(target=room.serve_forever, daemon=True).start()
    yield room.server_port
    room.shutdown()
    room.server_close()


def ask(port, method, path, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    raw = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
    if raw is not None:
        headers = {"Content-Type": "application/json", **headers}
    c.request(method, path, raw, {k.replace("_", "-"): v for k, v in headers.items()})
    reply = c.getresponse()
    data = reply.read()
    c.close()
    return reply, data


def test_a_campaign_runs_week_by_week_next_to_the_usual_way(port):
    reply, data = ask(port, "POST", "/api/new", {"world": 41, "teams": 3})
    first = json.loads(data)
    assert reply.status == 200 and first["found"] == [0] and first["first_week"] == 0
    for teams, area in ((3, None), (5, [0, 0, 40, 40])):
        reply, data = ask(port, "POST", "/api/next", {"teams": teams, "first": area})
        week = json.loads(data)
        assert reply.status == 200 and len(week["routes"]) == teams and not week["over"]
        assert 0 <= week["found"] <= first["mined"] and week["surveyed"] > 0
    rows = [c // first["cols"] for r in week["routes"] for c in r]
    assert sum(r < 40 for r in rows) > 0.6 * len(rows)


def test_the_page_knows_it_is_live(port):
    reply, data = ask(port, "GET", "/")
    assert reply.status == 200 and b'data-live="1"' in data
    assert reply.getheader("X-Content-Type-Options") == "nosniff"
    assert all(ask(port, "GET", p)[0].status == 200 for p in serve.FILES)
    assert ask(port, "HEAD", "/")[1] == b""


@pytest.mark.parametrize(
    "path",
    [
        "/../pyproject.toml",
        "/%2e%2e/pyproject.toml",
        "/results.json",
        "//etc/passwd",
        "/api/new",
    ],
)
def test_only_the_listed_files_are_served(port, path):
    assert ask(port, "GET", path)[0].status == 404


def test_requests_from_elsewhere_are_refused(port):
    body = {"world": 1, "teams": 1}
    assert ask(port, "GET", "/", Host="evil.example")[0].status == 403
    assert ask(port, "POST", "/api/new", body, Host="evil.example")[0].status == 403
    assert ask(port, "POST", "/api/new", body, Origin="http://evil.example")[0].status == 403
    assert ask(port, "POST", "/api/new", body, Content_Type="text/plain")[0].status == 415


@pytest.mark.parametrize(
    "body",
    [
        b"{",
        b"[]",
        b"[" * 3000,
        {"world": -1, "teams": 1},
        {"world": 1.5, "teams": 1},
        {"world": True, "teams": 1},
        {"world": 1, "teams": 99},
        {"world": 1},
        b"\xff\xfe",
    ],
)
def test_senseless_requests_get_a_plain_answer(port, body):
    reply, data = ask(port, "POST", "/api/new", body)
    assert reply.status == 400 and json.loads(data)["error"]


def test_large_and_impossible_requests_are_refused(port):
    assert ask(port, "POST", "/api/new", b" " * (serve.LIMIT + 1))[0].status == 413
    ask(port, "POST", "/api/new", {"world": 42, "teams": 2})
    for area in ([5, 5, 5, 9], [0, 0, 999, 5], "all", [0, 0, 1]):
        assert ask(port, "POST", "/api/next", {"teams": 2, "first": area})[0].status == 400
