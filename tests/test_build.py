import csv
import math
import sys
import unittest
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_gtfs as b


class FeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, cls.report = b.build(date(2026, 12, 22))

    def test_counts(self):
        t = self.tables
        self.assertEqual((len(t["routes"]), len(t["trips"]), len(t["stops"])), (17, 102, 492))
        self.assertEqual(sum(r["stops"] for r in self.report), 1479)

    def test_chainage_matches_stop_positions(self):
        """Every stop's distance along the line leads to a point next to that stop."""
        stops = {s["stop_id"]: (float(s["stop_lon"]), float(s["stop_lat"])) for s in self.tables["stops"]}
        lines = defaultdict(list)
        for p in self.tables["shapes"]:
            lines[p["shape_id"]].append((float(p["shape_dist_traveled"]), float(p["shape_pt_lon"]), float(p["shape_pt_lat"])))
        shape = {t["trip_id"]: t["shape_id"] for t in self.tables["trips"]}
        for r in self.tables["stop_times"]:
            if not r["trip_id"].endswith("-weekday"):
                continue
            s, line = float(r["shape_dist_traveled"]), lines[shape[r["trip_id"]]]
            i = max(1, next((i for i, p in enumerate(line) if p[0] >= s), len(line) - 1))
            p, q = line[i - 1], line[i]
            f = (s - p[0]) / ((q[0] - p[0]) or 1)
            at = (p[1] + f * (q[1] - p[1]), p[2] + f * (q[2] - p[2]))
            self.assertLess(b.dist(at, stops[r["stop_id"]]), 60, (r["trip_id"], r["stop_sequence"]))

    def test_public_names(self):
        for s in self.tables["stops"]:
            self.assertTrue(s["stop_name"])
            self.assertNotRegex(s["stop_name"].lower(), "provisional|sin nombre")
        for t in self.tables["trips"]:
            self.assertTrue(t["trip_headsign"])

    def test_times_increase(self):
        last = {}
        for r in self.tables["stop_times"]:
            if r["trip_id"] in last:
                self.assertGreater(r["arrival_time"], last[r["trip_id"]])
            last[r["trip_id"]] = r["arrival_time"]

    def test_calendar_and_holidays(self):
        c = self.tables["calendar"][0]
        self.assertEqual((c["start_date"], c["end_date"]), ("20261222", "20270321"))
        added = {r["date"] for r in self.tables["calendar_dates"] if r["exception_type"] == 1}
        self.assertEqual(added, {"20261225", "20270101", "20270111"})
        removed = Counter(r["date"] for r in self.tables["calendar_dates"] if r["exception_type"] == 2)
        self.assertEqual(set(removed), added)

    def test_end_date(self):
        self.assertEqual(b.end_date(date(2026, 11, 30), 3), date(2027, 2, 27))


if __name__ == "__main__":
    unittest.main()
