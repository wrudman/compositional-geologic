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
    protected = set()
    def add(*args, **kwargs):
        faces = sorted((f for f in Split.faces if f.bounded and f not in protected),
                       key=lambda f: -f.area)
        for face in faces:
            remaining = n - sum(f.bounded for f in Split.faces)
            interior = sum(0 < v.p.x < 1 and 0 < v.p.y < 1 for v in Split.vertices)
            budget = 8 - interior
            bends = max(0, min(6, round(budget / remaining - 1.4)))
            def proposal(f, path):
                return split_background(f, path=path, bends=max(1, bends))
            if guarded(proposal, face, bends > 0):
                return
        raise ValueError("Rejected background split")
    with transactions(), patch.object(B, "AddRandomFace", add):
        return B.BuildRandomMap(n, 1, 1, seed)
