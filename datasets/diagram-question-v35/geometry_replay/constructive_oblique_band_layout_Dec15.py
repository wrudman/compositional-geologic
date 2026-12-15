"""Seeded native partitions for shared-neighbor and extended-line tasks."""
from unittest.mock import patch

import BuildRandomMap as B
import Graph
import Split
import numpy as np
from constructive_HK_contact_examples_Nov27 import edge_at, face_at, vertex_at


def make_map(seed, n, tier, request, variant=0):
    rng = np.random.default_rng(seed)
    if tier != "simple":
        raise ValueError("This constructor builds simple counterparts")
    tasks = []
    if request["condition_id"] == "C-123":
        # Two nested corner cuts leave a diagonal band between the targets.
        count = int(request["property_level"]) // 2
        if n != count + 2:
            raise ValueError("Corner band requires one region per shared neighbor")
        inner = rng.uniform(.32, .60, 2)
        outer = rng.uniform(.78, .98, 2)
        for x, y in [inner, outer]:
            tasks.append(("EE", (x, 0), (0, y), []))
        for j in range(1, count):
            t = (j + rng.uniform(-.18, .18)) / count
            u = (j + rng.uniform(-.20, .20)) / count
            tasks.append(("EE", (inner[0]*t, inner[1]*(1-t)),
                          (outer[0]*u, outer[1]*(1-u)), []))
    else:
        crossed = int(request["property_level"])
        if n != 5 or crossed not in (2, 4):
            raise ValueError("Unsupported line setting")
        y = rng.uniform(.39, .56)
        if crossed == 4:
            # Nonparallel cuts leave two regions beyond the concave neighbor.
            for low, high in zip(sorted(rng.uniform(.47,.94,2)), sorted(rng.uniform(.20,.93,2))):
                tasks.append(("EE", (low,0), (high,1), []))
        a, b = (rng.uniform(.10,.16),y+.06), (rng.uniform(.24,.33),y)
        tasks.append(("Same", (0,y-.10), (0,y-.23), [a,b]))
        tasks.append(("VV", a, b, [(rng.uniform(.11,.20),y+.30),(rng.uniform(.34,.44),y-.17)]))
        if crossed == 2:
            tasks.extend([("EE", (0,.8), (rng.uniform(.22,.55),1), []),
                          ("EE", (rng.uniform(.52,.85),0), (1,rng.uniform(.38,.80)), [])])
    steps = iter(tasks)
    def add(*args, **kwargs):
        kind, a, b, nodes = next(steps)
        probe = nodes[0] if nodes else ((a[0]+b[0])/2, (a[1]+b[1])/2)
        face = face_at(*probe)
        path = [Graph.Vector(*v) for v in nodes]
        if kind == "EE":
            ok = Split.SplitFaceEE(face, edge_at(face,a), Graph.Vector(*a), edge_at(face,b), Graph.Vector(*b))
        elif kind == "Same":
            ok = Split.SplitFaceSameEdgePath(face, edge_at(face,a), Graph.Vector(*a), Graph.Vector(*b), path)
        else:
            ok = Split.SplitFaceVVPath(face, vertex_at(a), vertex_at(b), path)
        if not ok:
            raise ValueError("Rejected native band split")
        B.generation_trace.append(dict(split_type=kind, start=a, end=b, path=nodes))
    with patch.object(B, "AddRandomFace", add):
        return B.BuildRandomMap(n, 1, 1, seed)
