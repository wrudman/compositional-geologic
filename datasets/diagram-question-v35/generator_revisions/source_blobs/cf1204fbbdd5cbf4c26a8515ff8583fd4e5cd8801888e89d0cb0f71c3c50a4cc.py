"""Cross seven native strips on the extension of an interior reference edge."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B, Graph, Split
from constructive_HK_contact_examples_Nov27 import face_at, edge_at

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    cuts=np.arange(1,8)/8+rng.uniform(-.008,.008,7)
    step=0
    def split(structure_complexity='current'):
        nonlocal step
        if step<7:
            x=cuts[step]
            a,b=(x,0),(x,1)
            path=[(x+.032,.12),(x-.032,.25),(x,.38)]
            face=face_at(x+.02,.55)
        else:
            j=step-7
            strip=[3,2,5,4][j]
            y=[.56,.75,.80,.72][j]
            a,b=(cuts[strip-1],y),(cuts[strip],y)
            path=[]
            face=face_at((a[0]+b[0])/2,y)
        first,last=edge_at(face,a),edge_at(face,b)
        vec=Graph.Vector
        ok=(Split.SplitFaceEEPath(face,first,last,vec(*a),vec(*b),[vec(*p) for p in path]) if path else Split.SplitFaceEE(face,first,vec(*a),last,vec(*b)))
        if not ok:raise ValueError(f'Line strip split failed at {step}')
        B.generation_trace.append(dict(split_type='EEPath' if path else 'EE',sampling_policy='Oblique strip boundaries with an internal transverse edge'))
        step+=1
    with patch.object(B,'AddRandomFace',split):
        return B.BuildRandomMap(n,1,1,seed)
