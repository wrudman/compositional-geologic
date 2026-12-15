"""Create two simple faces with twelve corners, then subdivide corner fillers."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    lo,hi=rng.uniform(.46,.54,2)
    cuts=[((rng.uniform(.28,.38),0.),(0.,rng.uniform(.28,.38))),
          ((1-rng.uniform(.28,.38),1.),(1.,1-rng.uniform(.28,.38))),
          ((rng.uniform(.14,.19),0.),(0.,rng.uniform(.14,.19))),
          ((1-rng.uniform(.14,.19),1.),(1.,1-rng.uniform(.14,.19)))]
    cuts[2]=((0.,1-rng.uniform(.27,.37)),(rng.uniform(.26,.36),1.))
    cuts[3]=((1.,rng.uniform(.27,.37)),(1-rng.uniform(.26,.36),0.))
    cuts.append(((rng.uniform(.14,.19),0.),(0.,rng.uniform(.14,.19))))
    step=0
    def divide(*args):
        nonlocal step
        nodes=[]
        if step==0:
            a,b=(lo,0.),(hi,1.)
            for i,t in enumerate(np.linspace(0,1,11 if n==5 else 10)[1:-1]):
                x=(1-t)*lo+t*hi+(-1)**i*rng.uniform(.055,.085)
                nodes.append(Graph.Vector(x,t))
        else:a,b=cuts[step-1]
        f=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        ea,eb=edge_at(f,a),edge_at(f,b)
        ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),nodes) if nodes else Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b))
        if not ok:raise ValueError(f'native_corner_filler_split_{step}')
        B.generation_trace.append(dict(split_type='EEPath' if nodes else 'EE',start=a,end=b,path=[[q.x,q.y] for q in nodes]))
        step+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
