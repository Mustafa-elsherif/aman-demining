# Deployment

## Offline kit, for a machine with no network

On any machine with internet and Python 3.11 or newer:

```bash
python scripts/offline_kit.py --system windows --python 3.12   # or --system linux
```

This makes `dist/aman-offline-windows-py312.zip`: Aman, its two dependencies as ready-made packages, a list of SHA-256 sums, and a start script. Carry it to the field machine, unzip, and run `start.bat` (or `sh start.sh`). It checks every sum, installs into its own folder without touching the network, and opens the planning room at `http://localhost:8000`. The machine needs Python of the version named. To remove it, delete the folder.

Kits for Windows and Linux are attached to each [release](https://github.com/Mustafa-elsherif/aman-demining/releases).

## Container

```bash
docker build -t aman .
docker run --rm --read-only --cap-drop ALL -p 127.0.0.1:8000:8000 aman
```

It runs as an unprivileged user with a read-only file system and no capabilities. For the command line: `docker run --rm --network none aman replay --weeks 5`.

## The page alone

`docs/index.html` opens straight from the folder in any modern browser and replays one whole campaign, with no server and no Python.

## What the planning room exposes

`aman serve` listens on 127.0.0.1 only. It answers requests addressed to `localhost` or `127.0.0.1`, serves nine fixed files, and accepts two actions with checked, size-limited JSON. It keeps one campaign in memory and writes nothing to disk. It is a tool for one planner at one machine; it has no accounts, so do not put it on a shared network.
