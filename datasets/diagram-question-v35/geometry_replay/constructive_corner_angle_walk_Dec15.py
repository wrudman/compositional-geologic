"""Build a convex nine-angle target by trimming five corners with native cuts."""
from unittest.mock import patch

import BuildRandomMap as B
import Graph
import Split
import numpy as np
from constructive_HK_contact_examples_Nov27 import face_at
from trial_native_transactions_Dec11 import transactions, guarded
from contact_background_proposals_Dec11 import split_background


def make_map(seed, n):
    rng = np.random.default_rng(seed)
    step = 0
    def add(*args, **kwargs):
        nonlocal step
        target = face_at(.5, .5)
        for attempt in range(100):
            if step < 5:
                eligible = []
                for first, second in zip(target.edges, target.edges[1:] + target.edges[:1]):
                    a, b, c = first.tail.p, first.head.p, second.head.p
                    area = abs((a.x-b.x)*(c.y-b.y) - (a.y-b.y)*(c.x-b.x)) / 2
                    if area > .043:
                        eligible.append((first, second))
                if not eligible:
                    raise ValueError("No trimmable corner")
                first, second = eligible[int(rng.integers(len(eligible)))]
                a, b, c = first.tail.p, first.head.p, second.head.p
                u, v = rng.uniform(.29, .67, 2)
                p = Graph.Vector(b.x + u*(a.x-b.x), b.y + u*(a.y-b.y))
                q = Graph.Vector(b.x + v*(c.x-b.x), b.y + v*(c.y-b.y))
                ok = Split.SplitFaceEE(target, first, p, second, q)
            else:
                faces = sorted((f for f in Split.faces if f.bounded and f is not target and f.area > .020), key=lambda f: -f.area)
                if not faces:
                    raise ValueError("Insufficient background area")
                f = faces[int(rng.integers(min(len(faces), 3)))] if attempt % 3 else faces[0]
                ok = guarded(split_background, f, False)
            if ok:
                B.generation_trace.append(dict(split_type="EE", stage="corner" if step < 5 else "background"))
                step += 1
                return
        raise ValueError("Native split attempts exhausted")
    with transactions(), patch.object(B, "AddRandomFace", add):
        return B.BuildRandomMap(n, 1, 1, seed)
