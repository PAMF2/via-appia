"""Offline checks of the solver on networks small enough to solve by hand. Needs a C compiler."""
import unittest

import closures
import networks
from networks import Network, braess

NET = """<NUMBER OF ZONES> 2
<NUMBER OF NODES> 3
<FIRST THRU NODE> 3
<NUMBER OF LINKS> 2
<END OF METADATA>
~ init term capacity length time b power speed toll type ;
\t1\t3\t10\t1\t5\t0.15\t4\t0\t0\t1\t;
\t3\t2\t10\t1\t5\t0\t0\t0\t0\t1\t;
"""
TRIPS = """<NUMBER OF ZONES> 2
<END OF METADATA>
~ note : not a trip ;
Origin 1
    1 :  4.0;    2 :  7.5;
Origin 2
    1 :  0.0;
"""


def two_roads():
    """10 trips from 1 to 2 over two routes that cost v and 5 + v."""
    rows = [(1, 3, 1e-9, 1), (3, 2, 1e-9, 0), (1, 4, 5, 1), (4, 2, 1e-9, 0)]
    return Network(4, 2, 3, [(i, j, 1.0, 0.0, a, k / a, 1.0, 0.0, 0.0) for i, j, a, k in rows], {(1, 2): 10.0})


class SolverTests(unittest.TestCase):
    def test_textbook_paradox(self):
        net = braess()
        before, after = net.base(), net.close([3])
        self.assertAlmostEqual(before.total / 6, 92, places=6)
        self.assertAlmostEqual(after.total / 6, 83, places=6)
        self.assertAlmostEqual(before.cost[0], 92, places=6)

    def test_no_paradox_under_coordination(self):
        net = braess()
        before = net.base(optimum=True)
        self.assertAlmostEqual(before.total / 6, 83, places=6)
        for link in range(5):
            after = net.close([link])
            self.assertTrue(after is None or after.total >= before.total - 1e-6)

    def test_equal_times_on_used_routes(self):
        result = two_roads().base()
        self.assertAlmostEqual(result.flow[0], 7.5, places=6)
        self.assertAlmostEqual(result.flow[2], 2.5, places=6)
        self.assertAlmostEqual(result.cost[0], 7.5, places=6)

    def test_demand_and_capacity_change_the_answer(self):
        net = two_roads()
        self.assertAlmostEqual(net.base(0.5).total, 25, places=6)                  # 5 trips all fit on the first road
        self.assertAlmostEqual(net.base(capacity=[0.5] * 4).flow[0], 6.25, places=6)  # costs 2v and 5 + 2v
        self.assertAlmostEqual(net.base().flow[0], 7.5, places=6)

    def test_closures(self):
        net = two_roads()
        net.base()
        self.assertAlmostEqual(net.close([0]).total, 150, places=5)
        self.assertAlmostEqual(net.close([2]).total, 100, places=5)
        self.assertIsNone(net.close([0, 2]))                                       # no route left
        self.assertAlmostEqual(net.close([], cold=True).flow[0], 7.5, places=6)


class ZoneTests(unittest.TestCase):
    def test_no_traffic_through_a_zone(self):
        rows = [(1, 2, 1.0), (2, 3, 1.0), (1, 4, 5.0), (4, 3, 5.0)]
        links = [(i, j, 1.0, 0.0, a, 0.0, 0.0, 0.0, 0.0) for i, j, a in rows]
        self.assertAlmostEqual(Network(4, 3, 4, links, {(1, 3): 1.0}).base().total, 10)
        self.assertAlmostEqual(Network(4, 3, 1, links, {(1, 3): 1.0}).base().total, 2)


class FileTests(unittest.TestCase):
    def test_reads_the_format(self):
        nodes, zones, first, links = networks.parse_net(NET)
        self.assertEqual((nodes, zones, first, len(links)), (3, 2, 3, 2))
        self.assertEqual(networks.parse_trips(TRIPS), {(1, 2): 7.5})             # no trips inside a zone, no zeros
        net = Network(nodes, zones, first, links, {(1, 2): 10.0})
        self.assertAlmostEqual(net.base().cost[0], 5 * 1.15 + 5)
        self.assertEqual(net.closable(), [])

    def test_missing_link_is_an_error(self):
        with self.assertRaises(ValueError):
            networks.parse_net(NET.replace("LINKS> 2", "LINKS> 3"))


class CompareTests(unittest.TestCase):
    def test_counts_trips_that_lose(self):
        class Case:
            def __init__(self, total, cost):
                self.total, self.cost, self.gap = total, cost, 0
        net = Case(0, 0)
        net.trips = [30.0, 50.0, 20.0]
        row = closures.compare(net, Case(100, [1, 1, 1]), Case(99, [1.02, 0.9, 1.0005]))
        for got, want in zip(row, [-1, 30, 50, 2, 0]):
            self.assertAlmostEqual(got, want)


if __name__ == "__main__":
    unittest.main()
