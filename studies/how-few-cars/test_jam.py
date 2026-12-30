"""Offline tests: python -m unittest"""
import json
import os
import shutil
import subprocess
import unittest

import numpy as np

import jam


def bottleneck(peak=1.10, capacity=6000.0, hours=2.0, free=100.0, slow=30.0):
    """Ten detectors, 1 km apart, before a bottleneck. Arrivals exceed capacity for `hours`. The true answer is known."""
    quarters = np.arange(96)
    arrive = np.full(96, 0.6 * capacity)
    arrive[(quarters >= 28) & (quarters < 28 + hours * 4)] = peak * capacity
    queue, served, q = [], [], 0.0
    for a in arrive:
        out = min(capacity, a + q / jam.DT)
        q = q + (a - out) * jam.DT
        queue.append(q)
        served.append(out)
    queue, served = np.array(queue), np.array(served)
    room = served * (1 / slow - 1 / free)                       # extra vehicles per km inside the queue
    flow = np.tile(served, (10, 1, 1)).transpose(0, 1, 2).copy()
    speed = np.full((10, 1, 96), free)
    for t in range(96):
        left = queue[t]
        for i in range(9, -1, -1):                              # the queue grows backwards from the last detector
            part = min(left, room[t])
            if part > 0:
                speed[i, 0, t] = served[t] / (served[t] / free + part)
            left -= part
    sites = [dict(road="R", side="A", pos=float(i), sign=1) for i in range(10)]
    return dict(sites=sites, flow=flow, speed=speed), queue, served, arrive


class Queues(unittest.TestCase):
    def test_known_bottleneck(self):
        city, queue, served, arrive = bottleneck()
        found = [dict(q, **jam.measure(q)) for q in jam.queues(city, limit=0.95, free=np.full(10, 100.0))]
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0]["most"], queue.max(), delta=0.02 * queue.max())
        self.assertAlmostEqual(found[0]["hours"], queue.sum() * jam.DT, delta=0.02 * queue.sum() * jam.DT)
        # The last small remainder of the queue is too thin to count as jammed, so the measured share is slightly high.
        self.assertAlmostEqual(found[0]["most"] / found[0]["drivers"], queue.max() / (served[queue > 0].sum() * jam.DT), delta=0.01)

    def test_cut_matches_a_rerun_of_the_bottleneck(self):
        _, queue, served, arrive = bottleneck()
        on = queue > 0
        got = jam.cut_curve(served[on], queue[on])
        for cut in (0.02, 0.05, 0.09):
            q = total = 0.0
            for a in arrive * (1 - cut):
                q = max(0.0, q + (a - 6000) * jam.DT)
                total += q * jam.DT
            self.assertAlmostEqual(got[np.argmin(abs(jam.CUTS - cut))], total, delta=0.03 * queue.sum() * jam.DT)

    def test_no_cut_gives_back_the_measured_queue(self):
        rng = np.random.default_rng(1)
        q = np.abs(rng.normal(300, 100, 12))
        self.assertAlmostEqual(jam.cut_curve(np.full(12, 5000.0), q)[np.argmin(abs(jam.CUTS))], q.sum() * jam.DT)

    def test_share_for(self):
        curve = np.interp(jam.CUTS, [-0.1, 0, 0.1, 0.4], [20, 10, 0, 0])
        self.assertAlmostEqual(jam.share_for(curve, 0.5), 0.05)

    def test_direction_of_travel(self):
        sites = [dict(road="M", side="B", pos=p, sign=-1) for p in (1.0, 2.0, 3.0)]
        self.assertEqual(jam.lanes_of_road(sites)[("M", "B")], [2, 1, 0])

    def test_lengths_do_not_fill_gaps(self):
        sites = [dict(road="M", side="A", pos=p, sign=1) for p in (0.0, 1.0, 9.0)]
        self.assertEqual(list(jam.lengths(sites)), [1.0, 1.5, 1.5])

    def test_free_road_has_no_queue(self):
        city = dict(sites=[dict(road="M", side="A", pos=float(p), sign=1) for p in range(4)],
                    flow=np.full((4, 2, 96), 3000.0), speed=np.full((4, 2, 96), 105.0))
        self.assertEqual(jam.queues(city), [])

    def test_page_uses_the_same_steps(self):
        """The slider's function in web/app.js must agree with cut_curve. Needs node; skipped without it."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "web", "app.js")) as f:
            source = f.read()
        step = source[source.index("function left("):source.index("function profile(")]
        served, queue = [4000.0] * 6, [50.0, 200.0, 260.0, 180.0, 40.0, 0.0]
        code = f"const DT = 0.25;{step}console.log(JSON.stringify([0, 0.03, 0.1].map((c) => left({served}, {queue}, c).reduce((a, b) => a + b, 0) * DT)))"
        page = json.loads(subprocess.run([node, "-e", code], capture_output=True, text=True, check=True).stdout)
        ours = np.interp([0, 0.03, 0.1], jam.CUTS, jam.cut_curve(np.array(served), np.array(queue)))
        np.testing.assert_allclose(page, ours, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
