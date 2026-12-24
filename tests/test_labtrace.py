import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from labtrace import capture, compare, report, save_snapshot


def snapshot(port=80, ms=10.0):
    return {
        "version": 1,
        "target": {"host": "127.0.0.1", "port": port},
        "resolution": {"status": "ok", "ms": ms},
        "tcp": {"status": "ok", "ms": ms},
    }


class LabTraceTests(unittest.TestCase):
    def test_service_starts(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", 0))
            port = server.getsockname()[1]
            before = capture("127.0.0.1", port)
            server.listen()
            after = capture("127.0.0.1", port)

        self.assertEqual(before["tcp"]["status"], "failed")
        self.assertEqual(before["tcp"]["reason"], "refused")
        self.assertEqual(after["tcp"]["status"], "ok")
        self.assertIn("failed (connection refused) -> ok", report(compare(before, after)))

    def test_resolution_failure_skips_tcp(self):
        with patch("labtrace.socket.getaddrinfo", side_effect=socket.gaierror()):
            result = capture("lab.invalid", 8080)
        self.assertEqual(result["resolution"]["status"], "failed")
        self.assertEqual(result["tcp"]["status"], "skipped")

    def test_try_second_address(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind(("127.0.0.1", 0))
            port = server.getsockname()[1]
            server.listen()
            addresses = [
                (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", port, 0, 0)),
                (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", port)),
            ]
            with patch("labtrace.socket.getaddrinfo", return_value=addresses):
                result = capture("localhost", port)
        self.assertEqual(result["tcp"]["status"], "ok")

    def test_different_targets(self):
        with self.assertRaises(ValueError):
            compare(snapshot(port=80), snapshot(port=81))

    def test_invalid_snapshots(self):
        for bad in ([], {}, snapshot(ms=-1), snapshot(ms=float("nan"))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(bad, snapshot())

    def test_compare_successful_samples(self):
        result = compare(snapshot(ms=10.0), snapshot(ms=12.5))
        self.assertEqual(result["tcp"]["delta_ms"], 2.5)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "before.json"
            save_snapshot(path, snapshot())
            with self.assertRaises(FileExistsError):
                save_snapshot(path, snapshot(ms=20.0))
            self.assertEqual(json.loads(path.read_text())["tcp"]["ms"], 10.0)


if __name__ == "__main__":
    unittest.main()
