import csv
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from .replay import replay
from .scheduler import explore
from .schema import ROOT, canonical, load, require


def api(url):
    u = urlsplit(url)
    names = sorted(p.stem for p in (ROOT / "scenarios").glob("*.json"))
    if u.path == "/api/catalog":
        p = ROOT / "benchmarks/results.csv"
        return dict(
            scenarios={k: load(k)["description"] for k in names},
            results=list(csv.DictReader(p.read_text().splitlines()))
            if p.exists()
            else [],
        )
    require(u.path == "/api/run", "unknown route")
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    require(q["scenario"] in names, "unknown fixture")
    s = load(q["scenario"])
    result = {}
    for v in ("buggy", "fixed"):
        x = explore(s, v, q["mode"], int(q["limit"]), int(q["seed"]))
        runs = x.pop("runs")
        require(runs, "no completed paths within search budget")
        if v == "buggy":
            index = next((i for i, r in enumerate(runs) if r["failure"]), 0)
            choices = [e["choice"] for e in runs[index]["events"]]
        else:
            index = next(
                (
                    i
                    for i, r in enumerate(runs)
                    if [e["choice"] for e in r["events"]] == choices
                ),
                0,
            )
        result[v] = dict(x, count=len(runs), index=index + 1, trace=runs[index])
    return result


class Handler(BaseHTTPRequestHandler):
    def send_body(self, data, mime="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlsplit(self.path).path == "/":
            return self.send_body(
                (ROOT / "dashboard/index.html").read_bytes(), "text/html"
            )
        try:
            self.send_body(canonical(api(self.path)).encode())
        except (ValueError, KeyError) as e:
            self.send_body(canonical({"error": str(e)}).encode(), code=400)

    def do_POST(self):
        try:
            require(
                self.path == "/api/replay"
                and self.headers.get_content_type() == "application/json",
                "expected JSON replay",
            )
            n = int(self.headers["Content-Length"])
            require(0 < n <= 100000, "invalid trace size")
            t = json.loads(self.rfile.read(n))
            require(
                t["scenario"]["id"] in api("/api/catalog")["scenarios"]
                and t["scenario"] == load(t["scenario"]["id"]),
                "unknown fixture",
            )
            self.send_body(canonical(replay(t)).encode())
        except (KeyError, IndexError, AttributeError, TypeError, ValueError) as e:
            self.send_body(canonical({"error": str(e)}).encode(), code=400)


def serve(port):
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
