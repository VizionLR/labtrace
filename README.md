# LabTrace

Keep a record of what worked before a network change, then check it again.

You move a router, change a DNS setting, reconnect a NAS or modify a firewall rule. Something stops working. A fresh connectivity test tells you what happens now, but without a baseline it can be hard to tell what changed.

LabTrace is a small Python tool for saving and comparing these checks. The goal is to make the same troubleshooting workflow useful at home, in a student lab and on a small company's network.

This repository was originally a GitHub Pages placeholder. LabTrace development began in December 2026.

**Status:** early prototype. The current version checks name resolution and a TCP connection to one service. It has been tested on loopback, not in production or on a range of operating systems.

## Quick start

Requires Python 3.10 or later. No third-party packages.

Check a host and port you own or have permission to test:

```sh
python3 labtrace.py capture --host 127.0.0.1 --port 8765 --label before --out before.json
```

Open another terminal and start a local test service:

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Then repeat the check and compare the files:

```sh
python3 labtrace.py capture --host 127.0.0.1 --port 8765 --label after --out after.json
python3 labtrace.py compare before.json after.json
```

Example output (the time depends on your machine):

```text
Name resolution: ok -> ok (+1.51 ms; one sample)
TCP connection: failed (connection refused) -> ok
A change in these checks does not prove what caused it.
```

The example assumes port 8765 is free at the start. Stop the server with Ctrl+C. On Windows, use `py -3` instead of `python3` if needed.

## What it checks

- System name resolution, including the OS cache and local hosts file.
- A TCP connection to the chosen service, trying resolved addresses within a short time budget.
- Changes in status and elapsed time between two captures.

A successful TCP connection does not guarantee that the application works. A single time measurement is not a speed test, and name resolution is not necessarily a DNS query. The resolver uses the operating system's own timeout. Snapshots stay on your machine and contain the target and optional label, so review them before sharing.

## Where this could go

The aim is to replace the manual routine of running separate commands, saving outputs and trying to compare them from memory. It is not to replace Wireshark or a full monitoring system.

- **Next:** repeat measurements and show a useful summary of improvements or regressions.
- **Then:** define a small shareable scenario format; build guided checks for home networks, local services and network labs.
- **Later:** add a simple local UI, anonymized exports, and integrations for path diagnostics, firewall rules and quality-of-service lab tests.

See [design notes](docs/design-notes.md) for what we learned from existing tools.

## Development

```sh
python3 -m unittest discover -s tests -v
```

Issues and reproducible test cases are welcome. See [contribution plan](docs/contribution-plan.md). The initial prototype was prepared with AI assistance; please review and test before using it.

MIT license.
