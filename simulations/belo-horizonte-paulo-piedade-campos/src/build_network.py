#!/usr/bin/env python3
"""Build net/intersection.net.xml from data/osm_extract.txt with SUMO netconvert."""
from __future__ import annotations

import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRACT = ROOT / "data" / "osm_extract.txt"
NET = ROOT / "net" / "intersection.net.xml"

# The signals at the far ends of Avenida Barao Homem de Melo belong to other junctions.
STUDY_SIGNALS = {"29601623", "34060151"}
# Turn restrictions mapped in OpenStreetMap at the avenue: (from way, via node, to way, rule).
RESTRICTIONS = [
    ("964670320", "29601623", "222047441", "only_straight_on"),
    ("540818562", "5231208193", "1031338622", "no_u_turn"),
    ("1204966357", "29601623", "222047441", "no_right_turn"),
    ("1204966643", "34060151", "1031338623", "no_right_turn"),
]
# ASSUMPTION where OpenStreetMap has no maxspeed: default limits in Brazil's traffic code (CTB art. 61)
# for collector (40 km/h) and local (30 km/h) streets, and 20 km/h on the small roundabout.
DEFAULT_KMH = {"tertiary": "40", "secondary_link": "40", "residential": "30"}


def to_osm(path: Path) -> None:
    root = ET.Element("osm", version="0.6")
    rows = [line.split("|") for line in EXTRACT.read_text(encoding="utf-8").splitlines()]
    for _, nid, lat, lon, signal in (r for r in rows if r[0] == "n"):
        node = ET.SubElement(root, "node", id=nid, lat=lat, lon=lon)
        if signal and nid in STUDY_SIGNALS:
            ET.SubElement(node, "tag", k="highway", v="traffic_signals")
    for _, wid, _, highway, oneway, lanes, maxspeed, junction, name, refs in (r for r in rows if r[0] == "w"):
        way = ET.SubElement(root, "way", id=wid)
        for ref in refs.split():
            ET.SubElement(way, "nd", ref=ref)
        maxspeed = maxspeed or ("20" if junction else DEFAULT_KMH[highway])
        tags = dict(highway=highway, oneway=oneway, lanes=lanes, maxspeed=maxspeed, junction=junction, name=name)
        for k, v in tags.items():
            if v:
                ET.SubElement(way, "tag", k=k, v=v)
    for i, (src, via, dst, rule) in enumerate(RESTRICTIONS, 1):
        rel = ET.SubElement(root, "relation", id=str(i))
        for kind, ref, role in (("way", src, "from"), ("node", via, "via"), ("way", dst, "to")):
            ET.SubElement(rel, "member", type=kind, ref=ref, role=role)
        ET.SubElement(rel, "tag", k="type", v="restriction")
        ET.SubElement(rel, "tag", k="restriction", v=rule)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def build(out: Path = NET) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        osm = Path(tmp) / "in.osm"
        to_osm(osm)
        subprocess.run([
            "netconvert", "--osm-files", str(osm), "--output-file", str(out),
            "--geometry.remove", "--no-turnarounds", "--output.street-names",
            "--tls.discard-simple", "false", "--tls.guess", "false",
        ], check=True)


if __name__ == "__main__":
    build()
