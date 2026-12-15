"""Four corner cuts with seven consecutively rankable edges of the central face."""
import math
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    # Legs advance counterclockwise from each corner along the square boundary.
    for trial in range(15000):
        u,v=rng.uniform(.08,.79,(2,4))
        spans=1-u-np.roll(v,-1)
        if min(spans)<.075 or min(u*v)<.022:continue
        cuts=np.hypot(u,v)
        lengths=np.ravel(np.column_stack((cuts,spans)))
        for skip in (0,2,4,6):
            ordered=np.sort(np.delete(lengths,skip))
            if min(ordered[1:]/ordered[:-1])>=1.202 and (tier=='simple' or cuts[skip//2]>.72):break
        else:continue
        break
    else:raise ValueError('no_rank_separated_corner_cuts')
    corners=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    step=0
    def divide(*args):
        nonlocal step
        c=corners[step]
        a=c+u[step]*(corners[(step+1)%4]-c)
        b=c+v[step]*(corners[(step-1)%4]-c)
        mid=(a+b)/2
        f=face_at(*mid);ea,eb=edge_at(f,a),edge_at(f,b)
        nodes=[]
        if tier=='complex' and 2*step==skip:
            delta=b-a
            normal=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
            for j,t in enumerate(np.linspace(0,1,14)[1:-1]):
                nodes.append(Graph.Vector(*(a+t*delta+normal*((-1)**j)*.043)))
        if nodes:ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),nodes)
        else:ok=Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b))
        if not ok:raise ValueError(f'native_corner_cut_rejected_{step}')
        B.generation_trace.append(dict(split_type='EEPath' if nodes else 'EE',start=a.tolist(),end=b.tolist(),path=[[p.x,p.y] for p in nodes]))
        step+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
