import io
import json
import subprocess
import sys
import tempfile
import unittest

from replaylab.api import Handler, api
from replaylab.schema import ROOT


class Request:
    def __init__(self, data):
        self.data = data
        self.response = b""

    def makefile(self, *args):
        return io.BytesIO(self.data)

    def sendall(self, buf):
        self.response += buf


def http(path, body=None):
    payload = json.dumps(body).encode() if body else b""
    head = f"{'POST' if body else 'GET'} {path} HTTP/1.0\r\nContent-Type: application/json\r\nContent-Length: {len(payload)}\r\n\r\n"
    client = Request(head.encode() + payload)
    Handler(client, ("127.0.0.1", 123), None)
    return client.response.split(b"\r\n\r\n", 1)


class Integration(unittest.TestCase):
    def test_http(self):
        h, data = http("/api/run?scenario=last-item&mode=systematic&limit=20&seed=0")
        self.assertIn(b"200", h)
        x = json.loads(data)
        self.assertEqual(x["buggy"]["violations"], 12)
        self.assertEqual(x["fixed"]["violations"], 0)
        t = x["buggy"]["trace"]
        self.assertEqual(json.loads(http("/api/replay", t)[1]), t)
        t["events"][0]["fault"] = "cancel"
        self.assertIn(b"400", http("/api/replay", t)[0])
        self.assertIn(b"400", http("/api/run?scenario=unknown")[0])
        self.assertIn("last-item", api("/api/catalog")["scenarios"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as out:

            def run(*args):
                return subprocess.run(
                    [sys.executable, "-m", "replaylab", *args],
                    cwd=ROOT,
                    capture_output=True,
                )

            r = run("explore", "last-item", "--variant", "buggy", "--out", out)
            self.assertEqual(r.returncode, 1)
            self.assertIn(b"12 violations", r.stdout)
            self.assertEqual(
                run("replay", out + "/last-item-buggy-systematic-5.json").returncode, 0
            )
            self.assertEqual(
                run(
                    "explore", "last-item", "--max-schedules", "2", "--out", out
                ).returncode,
                3,
            )
            self.assertEqual(run("validate", "missing").returncode, 2)


class Recordings(unittest.TestCase):
    def test_dashboard_data(self):
        from replaylab.replay import replay

        page = (ROOT / "dashboard/offline.html").read_text()
        data = json.JSONDecoder().raw_decode(page.split("const snapshot=")[1])[0]
        self.assertEqual(data["catalog"], api("/api/catalog"))
        self.assertEqual(len(data["runs"]), 6)
        for name, modes in data["runs"].items():
            for mode, pair in modes.items():
                self.assertEqual(
                    pair, api(f"/api/run?scenario={name}&mode={mode}&limit=20&seed=17")
                )
                for cell in pair.values():
                    self.assertEqual(replay(cell["trace"]), cell["trace"])
