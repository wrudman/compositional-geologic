"""Seeded nested corner cuts with independently partitioned background."""
from unittest.mock import patch

import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import edge_at, face_at, vertex_at
from contact_background_proposals_Dec11 import split_background
from trial_native_transactions_Dec11 import transactions, guarded


def make_map(seed, n, tier, request):
    rng = np.random.default_rng(seed)
    center=tuple(rng.uniform(.43,.57,2))
    left=(0.,rng.uniform(.17,.31))
    right=(1.,rng.uniform(.19,.33))
    top=(rng.uniform(.29,.64),1.)
    step=0
    protected=set()
    def add(*args, **kwargs):
        nonlocal step
        if step<2:
            if step==0:
                f=face_at(*center)
                ok=Split.SplitFaceEEPath(f,edge_at(f,left),edge_at(f,right),Graph.Vector(*left),Graph.Vector(*right),[Graph.Vector(*center)])
            else:
                f=face_at(center[0],.8)
                ok=Split.SplitFaceVE(f,vertex_at(center),edge_at(f,top),Graph.Vector(*top))
            if not ok:raise ValueError("Rejected three-sector junction")
            B.generation_trace.append(dict(split_type="EEPath" if step==0 else "VE"))
            step+=1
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
