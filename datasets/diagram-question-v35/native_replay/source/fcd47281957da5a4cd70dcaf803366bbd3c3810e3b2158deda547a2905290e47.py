"""Place a nine-corner target beneath an oblique ridge and subdivide the other side."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B, Graph, Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    left=(0.,rng.uniform(.35,.55));right=(1.,rng.uniform(.24,.45))
    ridge=[(x,y+rng.uniform(-.045,.045)) for x,y in zip((.16,.32,.51,.67,.82),(.61,.45,.68,.38,.49))]
    def divide(*args):
        if not B.generation_trace:
            face=face_at(.5,.5)
            if not Split.SplitFaceEEPath(face,edge_at(face,left),edge_at(face,right),
                    Graph.Vector(*left),Graph.Vector(*right),[Graph.Vector(*p) for p in ridge]):
                raise ValueError('ridge_split_rejected')
            B.generation_trace.append(dict(split_type='EEPath',start=left,end=right,path=ridge))
            return
        target=face_at(.50,.10)
        choices=[f for f in Split.faces if f.bounded and f is not target]
        for i in range(100):
            weights=np.array([f.area**1.5 for f in choices]);face=choices[int(rng.choice(len(choices),p=weights/weights.sum()))]
            op=B.RandomlySplitVE if i%2 else B.RandomlySplitEE
            if tier=='complex' and rng.random()<.72:op=B.RandomlySplitEEPath
            prior=snapshot()
            if op(face) and validate_active():
                B.generation_trace.append(dict(split_type=op.__name__));return
            restore(prior)
        raise ValueError('ridge_background_exhausted')
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
