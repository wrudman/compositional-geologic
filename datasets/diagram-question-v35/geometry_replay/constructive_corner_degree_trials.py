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
    cuts = [(z + rng.uniform(-.018, .018), z + rng.uniform(-.018, .018))
            for z in np.linspace(.25, .83, count + 1)]
    protected = set()
    def add(*args, **kwargs):
        if cuts:
            x, y = cuts.pop(0)
            face = face_at(x / 2, y / 2)
            a, b = (x, 0), (0, y)
            if not Split.SplitFaceEE(face, edge_at(face, a), Graph.Vector(*a),
                                     edge_at(face, b), Graph.Vector(*b)):
                raise ValueError("Rejected corner cut")
            protected.add(face_at(.49*x, .49*y))
            B.generation_trace.append(dict(split_type="EE", start=a, end=b))
            return
        faces = sorted((f for f in Split.faces if f.bounded and f not in protected),
                       key=lambda f: -f.area)
        for face in faces:
            if guarded(split_background, face, tier == "complex"):
                return
        raise ValueError("Rejected background split")
    with transactions(), patch.object(B, "AddRandomFace", add):
        return B.BuildRandomMap(n, 1, 1, seed)
