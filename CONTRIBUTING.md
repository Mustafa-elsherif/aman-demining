# Contributing

```bash
pip install -e ".[dev]"
pytest                                   # about a minute
ruff check . && ruff format --check .
python tests/browser_smoke.py            # needs Playwright and Chrome
```

- **No real minefields**, in code, tests, issues or pictures. See [safety](docs/safety.md).
- Choose between ideas on worlds 1000 to 1999. Worlds 2000 onwards are the test; if a change was tried there first, say so in [evaluation.md](docs/evaluation.md).
- A change to what is believed, searched or routed needs a new run of `scripts/evaluate.py` and `scripts/calibrate.py`, and the results before and after in the pull request, including anything that got worse.
- `world.py` must keep breaking the model's assumptions. A generator that matches the model proves nothing.
- The page and the messages must keep saying that the mines are invented and that Aman never declares land safe.
