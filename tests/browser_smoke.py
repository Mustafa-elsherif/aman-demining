"""Open the page on a phone and a desktop size, in both languages, and use every control;
then run a campaign live through `aman serve`."""

import os
import re
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def watch(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    return errors


def fits(page):
    return page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 1


def exercise(page, url):
    errors = watch(page)
    page.goto(url)
    assert page.inner_text("h1") == "أمان" and page.get_attribute("html", "dir") == "rtl"
    assert page.is_hidden("#room") and fits(page)
    page.click("#lang")
    assert page.inner_text("h1") == "Aman" and "invented" in page.inner_text(".stamp")
    last = page.inner_text("#found")
    page.locator("#week").fill("0")
    assert page.inner_text("#found") != last and "Week 1 of 40" in page.inner_text("#week-label")
    for name in ("risk", "map", "routes", "truth"):
        button = page.locator(f"[data-layer={name}]")
        was = button.get_attribute("aria-pressed")
        button.click()
        assert button.get_attribute("aria-pressed") != was
        button.click()
    page.click("#play")
    page.wait_for_timeout(1800)
    assert int(page.input_value("#week")) >= 2
    page.click("#play")
    page.hover("#map", position={"x": 120, "y": 120})
    assert "Chance of contamination" in page.inner_text("#tip")
    page.hover("#curve", position={"x": 200, "y": 100})
    assert "Follow finds" in page.inner_text("#curve-tip")
    page.click("summary")
    assert page.locator("#table tr").count() == 8 and fits(page)
    assert page.locator("#ways .bar").count() == 7 and page.locator("#stress .bar").count() == 8
    assert page.locator("#curve polyline").count() == 5 and page.locator("#sheets svg").count() == 4
    assert not errors, errors


def exercise_live(browser):
    command = [sys.executable, "-m", "aman.cli", "serve", "--port", "0"]
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    room = subprocess.Popen(command, stdout=subprocess.PIPE, text=True, env=env)  # noqa: S603
    try:
        url = re.search(r"http://\S+", room.stdout.readline())[0]
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        errors = watch(page)
        page.goto(url)
        page.click("#lang")
        assert page.is_visible("#room") and page.is_disabled("#next")
        page.fill("#world", "7")
        page.fill("#team-count", "5")
        page.click("#start")
        expect(page.locator("#room-state")).to_contain_text("Ready", timeout=30_000)
        assert page.inner_text("#week-label") == "Before the first week"
        page.select_option("#first", "3")
        for week in (1, 2):
            page.click("#next")
            expect(page.locator("#room-state")).to_contain_text("this week", timeout=30_000)
            assert f"Week {week} of 40" in page.inner_text("#week-label")
            assert page.locator("#teams li").count() == 5
        box = page.locator("#map").bounding_box()
        page.mouse.move(box["x"] + 60, box["y"] + 60)
        page.mouse.down()
        page.mouse.move(box["x"] + 260, box["y"] + 240, steps=5)
        page.mouse.up()
        assert page.input_value("#first") == "5"  # drawn on the map
        page.click("#next")
        expect(page.locator("#week-label")).to_contain_text("Week 3", timeout=30_000)
        assert not errors, errors
        return page
    finally:
        room.terminate()
        room.wait(10)


with sync_playwright() as p:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(DOCS)))
    Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch(channel="chrome")
    for width in (390, 1440):
        page = browser.new_page(viewport={"width": width, "height": 1000})
        exercise(page, f"http://127.0.0.1:{server.server_port}/")
        print("passed", width)
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_timeout(600)
        if os.environ.get("CAPTURE") and width == 1440:
            page.screenshot(path=DOCS / "screen.png")
        if shots := os.environ.get("SHOTS"):
            page.screenshot(path=f"{shots}/{width}.png", full_page=True)
    page = browser.new_page()
    page.goto((DOCS / "index.html").as_uri())  # and straight from the folder, with no server
    assert page.inner_text("#found") != ""
    print("passed file")
    page = exercise_live(browser)
    if shots := os.environ.get("SHOTS"):
        page.screenshot(path=f"{shots}/live.png")
    print("passed live")
