"""Read TransportationNetworks files and solve traffic assignment with assign.c.

The files are for academic research and are not copied here. They are downloaded into ./data and
checked against the SHA-256 of the files this study read on 30 December 2026.
"""
import ctypes
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

HERE = Path(__file__).parent
DATA = HERE / "data"
SOURCE = "https://raw.githubusercontent.com/bstabler/TransportationNetworks/master/"
# name: (path of the files, published objective, minutes-per-cent toll weight, minutes-per-mile distance weight)
NETWORKS = {
    "Sioux Falls": ("SiouxFalls/SiouxFalls", 42.31335287107440e5, 0, 0),
    "Anaheim": ("Anaheim/Anaheim", None, 0, 0),
    "Winnipeg": ("Winnipeg/Winnipeg", 827911.494629963, 0, 0),
    "Barcelona": ("Barcelona/Barcelona", 1265654.92203176, 0, 0),
    "Chicago Sketch": ("Chicago-Sketch/ChicagoSketch", 17313018.7387477, 0.02, 0.04),
}
SHA256 = {
    "Anaheim_flow.tntp": "eecd21c2a908b6a1c6729045ea260e96df1de026f05281d341fc281f2552cebe",
    "Anaheim_net.tntp": "99933b415e9500b13907829c37a43cfa9141714fad5af279081e28e5f9356f9a",
    "Anaheim_trips.tntp": "906893854cd0db4479c0b5f07678ce5616fa8e42e2b997f918c378309c66a94e",
    "Barcelona_flow.tntp": "cee8df9f7930e52d5779aa6d3c14b25bcede54582c827971b5b5b3fe2f6aa345",
    "Barcelona_net.tntp": "74ea13010beca70c641417c38bc900d6d7a2a600f23f18f76e417f7090c69bbd",
    "Barcelona_trips.tntp": "de485bcc423ff66c8e6601ae718255614d19099c0d0536ffcdb62972e1fcbbe1",
    "ChicagoSketch_flow.tntp": "068ee541d0e4d06e1e829bebc629ecf18c0f1eaf3b8239aff82de7ac3631370b",
    "ChicagoSketch_net.tntp": "4396bff6101cb5ad3edaf0eb5b9aec051055cb7f0d85be907d24b43f98bf0027",
    "ChicagoSketch_trips.tntp": "efe68abffc4af09e344cf1e175cfc048c08f4cd8f1f5454f74371b40e8245edc",
    "SiouxFalls_flow.tntp": "5d0b83a22ecc3ce79dabb2b2972162b78c5eda571dcb5b3687429d8397654fee",
    "SiouxFalls_net.tntp": "ace99b24cec69c273ff0cf3d6d074110177f0cc0ae24b0c7a9f4f4cb5e27635c",
    "SiouxFalls_trips.tntp": "56f9566857f3f66730fd5c4232258d7ee3ac2931a476526331afd062f4958de7",
    "Winnipeg_flow.tntp": "6656dd38647f00879c31eeda533df8f34007e82cbbec03421457dfde2bae81a5",
    "Winnipeg_net.tntp": "b7958f3a25f3d80890b2a4d5c534dc0820d1b4c8e8debb8ddbb5f9eb6f0fb593",
    "Winnipeg_trips.tntp": "b5b8b08ca486b6213227401695fd8066db98821696513d512ddc4d9220d7397b",
}


def fetch(path):
    name = path.rsplit("/", 1)[1]
    target = DATA / name
    if not target.exists():
        DATA.mkdir(exist_ok=True)
        with urllib.request.urlopen(SOURCE + path, timeout=120) as answer:
            body = answer.read()
        if hashlib.sha256(body).hexdigest() != SHA256[name]:
            raise ValueError(f"{name} is not the file this study used. The source may have changed it.")
        target.write_bytes(body)
    return target.read_text(encoding="utf-8")


def parse_net(text):
    head, body = text.split("<END OF METADATA>")
    meta = {k.strip(): v.strip() for k, v in re.findall(r"<([^>]+)>\s*([^\r\n]*)", head)}
    rows = [line.replace(";", " ").split() for line in body.splitlines()]
    rows = [r for r in rows if r and not r[0].startswith("~")]
    if len(rows) != int(meta["NUMBER OF LINKS"]):
        raise ValueError(f"expected {meta['NUMBER OF LINKS']} links, read {len(rows)}")
    links = [(int(r[0]), int(r[1]), *map(float, r[2:9])) for r in rows]
    return int(meta["NUMBER OF NODES"]), int(meta["NUMBER OF ZONES"]), int(meta["FIRST THRU NODE"]), links


def parse_trips(text):
    trips, origin = {}, None
    for line in text.split("<END OF METADATA>")[1].splitlines():
        if line.strip().startswith("Origin"):
            origin = int(line.split()[1])
        elif origin:
            for item in line.split(";"):
                if ":" in item:
                    dest, number = item.split(":")
                    if float(number) > 0 and int(dest) != origin:      # trips inside a zone use no road
                        trips[origin, int(dest)] = trips.get((origin, int(dest)), 0) + float(number)
    return trips


def parse_flow(text):
    rows = [line.split() for line in text.splitlines()[1:] if line.strip()]
    return {(int(r[0]), int(r[1])): float(r[2]) for r in rows}


_lib = None


def library():
    global _lib
    if _lib is None:
        folder = tempfile.mkdtemp()
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", f"{folder}/assign.so", str(HERE / "assign.c"), "-lm"], check=True)
        _lib = ctypes.CDLL(f"{folder}/assign.so")
        _lib.net_new.restype = ctypes.c_void_p
        _lib.net_solve.restype = ctypes.c_double
    return _lib


def doubles(x):
    return (ctypes.c_double * len(x))(*x)


def ints(x):
    return (ctypes.c_int * len(x))(*x)


class Result:
    """Flows, total time, door-to-door time of each pair and the relative gap that was reached."""

    def __init__(self, network, gap, flow, cost, k):
        self.gap, self.flow, self.cost = gap, list(flow), list(cost)
        self.total = sum(v * (a + b * v ** p) if v > 0 else 0 for v, a, b, p in zip(self.flow, network.a, k, network.p))


class Network:
    def __init__(self, nodes, zones, first_thru, links, trips, toll=0, distance=0):
        self.links, self.zones, self.first_thru = links, zones, first_thru
        self.pairs = sorted(trips)
        self.trips = [trips[p] for p in self.pairs]
        self.a = [t + toll * charge + distance * length for _, _, _, length, t, _, _, _, charge in links]
        self.p = [r[6] if r[5] else 0.0 for r in links]
        self.k = [r[4] * r[5] / r[2] ** r[6] if r[5] else 0.0 for r in links]
        self.true_k, self.ready = self.k, False
        first = [r[0] - 1 for r in links]
        self.handle = ctypes.c_void_p(library().net_new(
            nodes, len(links), first_thru - 1, ints(first), ints([r[1] - 1 for r in links]), doubles(self.a), doubles(self.k),
            doubles(self.p), len(self.pairs), ints([o - 1 for o, _ in self.pairs]), ints([d - 1 for _, d in self.pairs]),
            doubles(self.trips)))

    def __del__(self):
        if getattr(self, "handle", None):
            library().net_free(self.handle)

    def _solve(self, k, tol, rounds):
        flow, cost = (ctypes.c_double * len(self.links))(), (ctypes.c_double * len(self.pairs))()
        gap = library().net_solve(self.handle, ctypes.c_double(tol), rounds, flow, cost)
        return None if gap == -1 else Result(self, gap, flow, cost, k)

    def base(self, demand=1.0, optimum=False, capacity=None, tol=1e-10, rounds=400):
        """Solve with every road open and keep the answer as the starting point for closures."""
        self.true_k = [k / c ** p for k, c, p in zip(self.k, capacity, self.p)] if capacity else self.k
        seen = [k * (p + 1) for k, p in zip(self.true_k, self.p)] if optimum else self.true_k
        if self.ready:
            library().net_close(self.handle, 0, None, 0)
        library().net_set(self.handle, doubles(seen), doubles([t * demand for t in self.trips]))
        result = self._solve(self.true_k, tol, rounds)
        library().net_save(self.handle)
        self.ready = True
        return result

    def close(self, closed, cold=False, tol=1e-10, rounds=400):
        """Close links and solve again. None means that some trip has no route left."""
        library().net_close(self.handle, len(closed), ints(closed), int(cold))
        return self._solve(self.true_k, tol, rounds)

    def objective(self, flow):
        return sum(a * v + (k * v ** (p + 1) / (p + 1) if v > 0 else 0) for v, a, k, p in zip(flow, self.a, self.true_k, self.p))

    def closable(self):
        """Roads between junctions. A link that joins a zone to the network is not a road."""
        limit = 1 if self.zones == max(max(r[0], r[1]) for r in self.links) else self.zones + 1
        return [i for i, r in enumerate(self.links) if r[0] >= limit and r[1] >= limit]


def load(name):
    path, _, toll, distance = NETWORKS[name]
    nodes, zones, first, links = parse_net(fetch(path + "_net.tntp"))
    return Network(nodes, zones, first, links, parse_trips(fetch(path + "_trips.tntp")), toll, distance)


def published(name):
    flows = parse_flow(fetch(NETWORKS[name][0] + "_flow.tntp"))
    return flows, NETWORKS[name][1]


def braess():
    """The textbook network: 6 drivers from node 1 to node 2. Links 1-3 and 4-2 cost 10v, 1-4 and 3-2 cost 50 + v, 3-4 costs 10 + v."""
    rows = [(1, 3, 1e-9, 10), (1, 4, 50, 1), (3, 2, 50, 1), (3, 4, 10, 1), (4, 2, 1e-9, 10)]
    links = [(i, j, 1.0, 0.0, a, k / a, 1.0, 0.0, 0.0) for i, j, a, k in rows]
    return Network(4, 2, 3, links, {(1, 2): 6.0})
