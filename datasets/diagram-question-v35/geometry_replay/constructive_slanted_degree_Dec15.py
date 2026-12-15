"""Seeded nested corner cuts with independently partitioned background."""
from unittest.mock import patch

import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import edge_at, face_at
from contact_background_proposals_Dec11 import split_background
from trial_native_transactions_Dec11 import transactions, guarded


def make_map(seed, n, tier, request):
    rng = np.random.default_rng(seed)
    count = int(request["property_level"])
    cuts = iter(np.linspace(.095, .56, count))
    protected = set()
    def add(*args, **kwargs):
        x = next(cuts, None)
        if x is not None:
            a = (x + rng.uniform(-.006,.006), 0)
            b = (x + rng.uniform(-.006,.006), 1)
            face = face_at(x, .5)
            path = [Graph.Vector(x + .065, .36), Graph.Vector(x - .035, .61)]
            if not Split.SplitFaceEEPath(face, edge_at(face,a), edge_at(face,b),
                                         Graph.Vector(*a), Graph.Vector(*b), path):
                raise ValueError("Rejected strip split")
            protected.add(face_at(x-.035, .5))
            B.generation_trace.append(dict(split_type="EEPath", start=a, end=b))
            return
        faces = sorted((f for f in Split.faces if f.bounded and f not in protected),
                       key=lambda f: -f.area)
        for face in faces:
            remaining = n - sum(f.bounded for f in Split.faces)
            interior = sum(0 < v.p.x < 1 and 0 < v.p.y < 1 for v in Split.vertices)
            budget = round(2.5 * n) - interior
            bends = max(0, min(6, round(budget / remaining - 1.4)))
            def proposal(f, path):
                return split_background(f, path=path, bends=max(1, bends))
            if guarded(proposal, face, tier == "complex" and bends > 0):
                return
        raise ValueError("Rejected background split")
    with transactions(), patch.object(B, "AddRandomFace", add):
        return B.BuildRandomMap(n, 1, 1, seed)
