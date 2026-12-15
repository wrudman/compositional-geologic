"""Rank six shared lengths on opposite sides of a straight central region."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import face_at, edge_at, vertex_at
from trial_native_transactions_Dec11 import transactions


def make_map(seed, n, tier, request, variant=0):
    rng = np.random.default_rng(seed)
    left, right = rng.uniform(.28, .38), rng.uniform(.61, .72)
    heights = [[.102, .138, .760], [.212, .293, .495]]
    if rng.random() < .5:
        heights.reverse()
    paths = []
    branches = []
    for boundary, frame, lengths in zip((left, right), (0., 1.), heights):
        rng.shuffle(lengths)
        hubs = [(boundary + (-1)**j * .032, y) for j, y in enumerate(np.cumsum(lengths)[:-1])]
        paths.append(((boundary, 0.), (boundary, 1.), hubs, False))
        for j, (x, y) in enumerate(hubs):
            a = (x, y)
            b = (frame, y + rng.uniform(-.025, .025))
            count = 3 + j
            nodes = []
            for i, t in enumerate(np.linspace(0,1,count+2)[1:-1]):
                point = np.array(a)*(1-t) + np.array(b)*t
                nodes.append((point[0], point[1] + (-1)**i * .028))
            branches.append((a,b,nodes,True))
    step = iter(paths + branches)

    def divide(*args):
        a, b, points, branch = next(step)
        f = face_at(*np.mean([a,b],axis=0))
        eb = edge_at(f,b)
        nodes = [Graph.Vector(*p) for p in points]
        if branch:
            ok = Split.SplitFaceVEPath(f,vertex_at(a),eb,Graph.Vector(*b),nodes)
        else:
            ok = Split.SplitFaceEEPath(f,edge_at(f,a),eb,Graph.Vector(*a),Graph.Vector(*b),nodes)
        if not ok:
            raise ValueError('native_ranked_band_split')
        B.generation_trace.append(dict(split_type='VEPath' if branch else 'EEPath', start=list(a), end=list(b), path=[[p.x, p.y] for p in nodes]))
    with transactions(), patch.object(B, 'AddRandomFace', divide):
        return B.BuildRandomMap(n, 1, 1, seed)
