"""Partition a shallow top triangle into four regions while retaining its bottom apex."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import face_at, edge_at
from trial_native_transactions_Dec11 import transactions


def make_map(seed, n, tier, request, variant=0):
    rng = np.random.default_rng(seed)
    left = np.array([rng.uniform(.06,.11),1.])
    right = np.array([rng.uniform(.89,.94),1.])
    apex = np.array([rng.uniform(.46,.54),rng.uniform(.30,.40)])
    step = 0

    def divide(*args):
        nonlocal step
        if step == 0:
            f = face_at(.5,.5)
            edge = edge_at(f,left)
            ok = Split.SplitFaceSameEdgePath(f,edge,Graph.Vector(*left),Graph.Vector(*right),[Graph.Vector(*apex)])
        else:
            t = [.39,.62,.82][step-1]
            a = apex+t*(left-apex)
            b = apex+t*(right-apex)
            f = face_at(*((a+b)/2))
            nodes = []
            count = [0,2,3][step-1]
            for i, fraction in enumerate(np.linspace(0,1,count+2)[1:-1]):
                x,y = a+(b-a)*fraction
                nodes.append(Graph.Vector(x,y+(-1)**i*rng.uniform(.033,.050)))
            ok = Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),nodes) if nodes else Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
        if not ok:
            raise ValueError(f'native_triangle_partition_{step}')
        B.generation_trace.append(dict(split_type='SameEdgePath' if step==0 else 'EEPath',step=step))
        step += 1

    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
