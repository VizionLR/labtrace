"""Save two connectivity checks and see what changed."""
import argparse
import json
import math
import socket
import time
from datetime import datetime, timezone
from pathlib import Path


def elapsed_ms(start):
    return round((time.monotonic() - start) * 1000, 2)


def tcp_check(addresses, timeout):
    start = time.monotonic()
    errors = set()

    for family, kind, protocol, _, address in addresses:
        remaining = timeout - (time.monotonic() - start)
        if remaining <= 0:
            errors.add("timeout")
            break
        try:
            with socket.socket(family, kind, protocol) as conn:
                conn.settimeout(min(remaining, 1.0))
                conn.connect(address)
            return {"status": "ok", "ms": elapsed_ms(start)}
        except TimeoutError:
            errors.add("timeout")
        except ConnectionRefusedError:
            errors.add("refused")
        except OSError:
            errors.add("connection_error")

    reason = errors.pop() if len(errors) == 1 else "multiple_errors"
    return {"status": "failed", "ms": elapsed_ms(start), "reason": reason}


def capture(host, port, timeout=2.0, label=""):
    """Resolve and connect to one explicitly selected service."""
    if not host or not 1 <= port <= 65535:
        raise ValueError("Provide a hostname or IP and a port between 1 and 65535.")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Timeout must be positive.")

    snapshot = {
        "version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": {"host": host, "port": port},
    }
    if label:
        snapshot["label"] = label

    start = time.monotonic()
    try:
        # Use the same system resolver as most local applications.
        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        addresses = []

    if not addresses:
        snapshot["resolution"] = {
            "status": "failed", "ms": elapsed_ms(start), "reason": "not_resolved"
        }
        snapshot["tcp"] = {"status": "skipped", "ms": None}
        return snapshot

    snapshot["resolution"] = {"status": "ok", "ms": elapsed_ms(start)}
    snapshot["tcp"] = tcp_check(addresses, timeout)
    return snapshot


def check_snapshot(data):
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Expected a version 1 snapshot.")
    target = data.get("target")
    if (
        not isinstance(target, dict)
        or not isinstance(target.get("host"), str)
        or not target["host"]
        or type(target.get("port")) is not int
        or not 1 <= target["port"] <= 65535
    ):
        raise ValueError("Invalid snapshot target.")

    for key in ("resolution", "tcp"):
        check = data.get(key)
        if not isinstance(check, dict) or check.get("status") not in (
            "ok", "failed", "skipped"
        ):
            raise ValueError(f"Invalid {key} observation.")
        ms = check.get("ms")
        if check["status"] == "skipped":
            if ms is not None:
                raise ValueError(f"Skipped {key} should not have a duration.")
        elif type(ms) not in (int, float) or not math.isfinite(ms) or ms < 0:
            raise ValueError(f"Invalid {key} duration.")


def compare(before, after):
    check_snapshot(before)
    check_snapshot(after)
    if before["target"] != after["target"]:
        raise ValueError("Both snapshots must use the same host and port.")

    changes = {}
    for key in ("resolution", "tcp"):
        old, new = before[key], after[key]
        change = {
            "before": old["status"],
            "after": new["status"],
            "before_reason": old.get("reason"),
            "after_reason": new.get("reason"),
        }
        if old["status"] == new["status"] == "ok":
            change["delta_ms"] = round(new["ms"] - old["ms"], 2)
        changes[key] = change
    return changes


REASONS = {
    "timeout": "timed out",
    "refused": "connection refused",
    "not_resolved": "name not resolved",
    "connection_error": "connection error",
    "multiple_errors": "multiple connection errors",
}


def describe(status, reason=None):
    detail = REASONS.get(reason) if isinstance(reason, str) else None
    return f"{status} ({detail})" if detail else status


def report(changes):
    lines = []
    for key, check in changes.items():
        name = "Name resolution" if key == "resolution" else "TCP connection"
        old = describe(check["before"], check["before_reason"])
        new = describe(check["after"], check["after_reason"])
        line = f"{name}: {old} -> {new}"
        if "delta_ms" in check:
            line += f" ({check['delta_ms']:+.2f} ms; one sample)"
        lines.append(line)
    lines.append("A change in these checks does not prove what caused it.")
    return "\n".join(lines)


def save_snapshot(path, snapshot):
    # Exclusive creation protects the baseline from accidental overwrites.
    with path.open("x", encoding="utf-8") as file:
        json.dump(snapshot, file, indent=2)
        file.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)

    record = commands.add_parser("capture", help="Check a service you may test.")
    record.add_argument("--host", required=True)
    record.add_argument("--port", required=True, type=int)
    record.add_argument("--label", default="", help="Optional note, e.g. 'after wifi change'.")
    record.add_argument("--out", required=True, type=Path)

    diff = commands.add_parser("compare", help="Compare two saved snapshots.")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    args = parser.parse_args()

    try:
        if args.action == "capture":
            if args.out.exists():
                raise FileExistsError("Output already exists; choose a different filename.")
            snapshot = capture(args.host, args.port, label=args.label)
            save_snapshot(args.out, snapshot)
            for key, name in (("resolution", "Name resolution"), ("tcp", "TCP connection")):
                check = snapshot[key]
                print(f"{name}: {describe(check['status'], check.get('reason'))}")
            print(f"Saved to {args.out}")
        else:
            before = json.loads(args.before.read_text(encoding="utf-8"))
            after = json.loads(args.after.read_text(encoding="utf-8"))
            print(report(compare(before, after)))
    except (OSError, ValueError, UnicodeError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    main()
