import copy
import itertools
import unittest

from replaylab.replay import replay
from replaylab.scheduler import Actor, World, explore
from replaylab.schema import ROOT, canonical, load, submit, validate


class Core(unittest.TestCase):
    def test_oracle(self):
        # Choose three positions for actor A. Both reads must precede either write.
        schedules = {}
        for slots in itertools.combinations(range(6), 3):
            order = "".join("A" if i in slots else "B" for i in range(6))
            schedules[order] = order[0] != order[1]
        runs = explore(load("last-item"), "buggy")["runs"]
        self.assertEqual(len(runs), 20)
        self.assertEqual(
            schedules,
            {
                "".join(e["actor"] for e in r["events"]): bool(r["failure"])
                for r in runs
            },
        )

    def test_suite(self):
        for p in (ROOT / "scenarios").glob("*.json"):
            s = load(str(p))
            for variant in ("buggy", "fixed"):
                x = explore(s, variant)
                self.assertFalse(x["cuts"])
                self.assertEqual(bool(x["violations"]), variant == "buggy", p)
                for r in x["runs"]:
                    self.assertEqual(r["status"], "completed")
                    self.assertTrue(all(r["hits"]))
                    self.assertEqual(replay(r), r)
                y = explore(s, variant, dedup=True)
                self.assertEqual(
                    {
                        (canonical(t["final"]), canonical(t["failure"]))
                        for t in x["runs"]
                    },
                    {
                        (canonical(t["final"]), canonical(t["failure"]))
                        for t in y["runs"]
                    },
                )

    def test_random_property(self):
        for seed in range(40):
            s = load("last-item")
            s["initial"]["stock"] = seed % 5
            a = explore(s, "fixed", "random", 1, seed)
            self.assertFalse(a["violations"])
            self.assertEqual(a, explore(copy.deepcopy(s), "fixed", "random", 1, seed))

    def test_replay(self):
        r = explore(load("last-item"), "buggy", "random", 1)["runs"][0]
        for _ in range(4):
            self.assertEqual(canonical(r), canonical(replay(r)))
        r["events"][2]["after"] = "bad"
        with self.assertRaisesRegex(ValueError, "event 3"):
            replay(r)
        r["engine"] = "old"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            replay(r)

    def test_isolation(self):
        s = load("last-item")
        a = explore(s, "buggy", "fixed")["runs"][0]
        a["final"]["stock"] = 99
        self.assertEqual(explore(s, "buggy", "fixed")["runs"][0]["final"]["stock"], 0)

    def test_faults(self):
        for kind in ["timeout", "lost_ack", "duplicate", "cancel", "unavailable"]:
            s = load("lost-ack")
            s["faults"][0]["kind"] = kind
            t = explore(s)["runs"][0]
            e = next(e for e in t["events"] if e["fault"])
            self.assertEqual(
                e["phase"], "ack" if kind in ("lost_ack", "duplicate") else "commit"
            )
            self.assertEqual(t["hits"], [1])
            self.assertEqual(t["final"]["net"], 0 if kind == "cancel" else -1250)
            self.assertEqual(bool(t["failure"]), kind == "cancel")
            if kind in ("duplicate", "lost_ack"):
                self.assertEqual(explore(s, "buggy")["runs"][0]["final"]["net"], -2500)

    def test_miss_and_exhaustion(self):
        s = load("lost-ack")
        s["bounds"]["attempts"] = 1
        self.assertEqual(explore(s)["runs"][0]["events"][-1]["outcome"], "exhausted")
        s["faults"][0]["attempt"] = 2
        self.assertEqual(explore(s)["runs"][0]["hits"], [0])

    def test_limits(self):
        for key in ("depth", "events", "branches", "schedules"):
            s = load("last-item")
            s["bounds"][key] = 1
            self.assertIn(key, explore(s)["cuts"])
        self.assertEqual(World({}, [Actor("a")], [], []).status(), "deadlocked")

    def test_adapter(self):
        s = load("last-item")
        actors = copy.deepcopy(s["actors"])
        self.assertEqual(submit(s, actors), s)
        actors[0]["steps"][0]["tool"] = "shell"
        with self.assertRaises(ValueError):
            submit(s, actors)
        s["bounds"]["events"] = -1
        with self.assertRaises(ValueError):
            validate(s)


class Regression(unittest.TestCase):
    def test_first_divergence(self):
        trace = explore(load("lost-ack"), "buggy")["runs"][0]
        trace["states"][1] = "changed"
        trace["events"][2]["fault"] = None
        with self.assertRaisesRegex(ValueError, "event 1"):
            replay(trace)

    def test_truncated_replay(self):
        s = load("last-item")
        s["bounds"]["depth"] = 2
        r = explore(s)["runs"][0]
        self.assertEqual(replay(r)["status"], "truncated")

    def test_budget_clock(self):
        from unittest.mock import patch

        with patch("replaylab.scheduler.time.monotonic", side_effect=[0, 11, 12]):
            x = explore(load("last-item"))
        self.assertEqual(x["cuts"], ["seconds"])
        self.assertFalse(x["runs"])

    def test_recorded_paths(self):
        for path in (ROOT / "benchmarks").glob("*-buggy-*.json"):
            import json

            self.assertTrue(replay(json.loads(path.read_text()))["failure"])
