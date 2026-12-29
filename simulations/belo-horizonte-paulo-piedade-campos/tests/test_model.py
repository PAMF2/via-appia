"""Checks on the map extract, signal plan and shared demand. No test asserts which scenario wins."""
import csv
import hashlib
from collections import Counter

import xml.etree.ElementTree as ET

import sumolib

from src.run import (
    AVENUE, EXIT_TO_AVENUE, HOUR_S, LEVELS, NET, PATTERNS, RESULTS, ROOT, SCENARIOS, SEEDS, SINKS, SOURCES,
    arrival, make_trips, signal_plan, write_inputs,
)

NETWORK = sumolib.net.readNet(str(NET), withPrograms=True)


def test_map_extract_is_unchanged():
    digest = hashlib.sha256((ROOT / "data" / "osm_extract.txt").read_bytes()).hexdigest()
    assert digest == "64b506b51d9c42a6ff4910b616f99dede540b491adf012fd7c176f1f70ad5ed3"


def test_roundabout_has_four_arms_and_every_trip_has_a_path():
    assert [len(r.getEdges()) for r in NETWORK.getRoundabouts()] == [4]
    for sources in SOURCES.values():
        for src, _ in sources:
            for sinks in SINKS.values():
                for dst, _ in sinks:
                    if src.lstrip("-") != dst.lstrip("-"):
                        assert NETWORK.getShortestPath(NETWORK.getEdge(src), NETWORK.getEdge(dst))[0], (src, dst)


def test_signal_links_match_plan_and_never_give_conflicting_green():
    side = {"29601623": {0}, "34060151": {2, 3}}
    avenue_edges = {"29601623": "964670320", "34060151": AVENUE["av_nb"][0]}
    for tls in NETWORK.getTrafficLights():
        for src, _, link in tls.getConnections():
            assert (src.getEdge().getID() != avenue_edges[tls.getID()]) == (link in side[tls.getID()])
    for cfg in SCENARIOS.values():
        for tls, phases in signal_plan(cfg["side_green"]).items():
            assert sum(d for d, _ in phases) == 100
            for _, state in phases:
                moving = {i for i, c in enumerate(state) if c in "Gy"}
                assert not (moving & side[tls] and moving - side[tls])


def test_scenarios_share_vehicles_and_peak_holds_half_the_trips():
    peaked = make_trips(1000, "toward_avenue", 42, True)
    flat = make_trips(1000, "toward_avenue", 42, False)
    assert Counter(t[1:] for t in peaked) == Counter(t[1:] for t in flat)
    times = [arrival(i / 1000, True) for i in range(1000)]
    assert times == sorted(times) and max(times) < HOUR_S
    assert abs(sum(1200 <= t < 2400 for t in times) - 500) <= 1
    for spec in PATTERNS.values():
        assert abs(sum(spec["entry"].values()) - 1) < 1e-9
        assert all(abs(sum(d.values()) - 1) < 1e-9 for d in spec["dest"].values())


def test_avenue_traffic_uses_both_lanes(tmp_path):
    """An early version put all southbound avenue cars in one lane and faked a large avenue delay."""
    write_inputs(tmp_path, make_trips(1000, "toward_avenue", 42, True), 30)
    lanes = {name: Counter() for name in AVENUE}
    for t in ET.parse(tmp_path / "trips.xml").getroot().iter("trip"):
        for name in AVENUE:
            if name in t.attrib["id"]:
                lanes[name][t.attrib["departLane"]] += 1
    for used in lanes.values():
        assert set(used) == {"0", "1"} and abs(used["0"] - used["1"]) <= 1


def test_committed_runs_are_complete():
    rows = list(csv.DictReader((RESULTS / "runs.csv").open(encoding="utf-8")))
    assert len(rows) == len(PATTERNS) * len(LEVELS) * len(SCENARIOS) * len(SEEDS)
    assert all(int(r["missing_or_unfinished"]) == 0 for r in rows)
    assert NETWORK.getEdge(EXIT_TO_AVENUE).getLaneNumber() == 1
