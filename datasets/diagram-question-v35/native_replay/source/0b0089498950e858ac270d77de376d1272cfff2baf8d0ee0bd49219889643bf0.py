"""Native separators with a detailed upper interface and distinct lower references."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from trial_native_transactions_Dec11 import transactions
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    heights=iter(np.linspace(.14,.84,n-1))
    def split(*args):
        y=next(heights)
        slope=rng.uniform(-.055,.055)
        a=(0.,y-slope)
        b=(1.,y+slope)
        f=face_at(.5,y)
        ea,eb=edge_at(f,a),edge_at(f,b)
        count=(12 if n==5 else 15) if y>.8 else 0
        nodes=[Graph.Vector(t,y+(2*t-1)*slope+(-1)**i*.043) for i,t in enumerate(np.linspace(0,1,count+2)[1:-1])]
        if count:ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),nodes)
        else:ok=Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b))
        if not ok:raise ValueError('native_band_split_rejected')
        B.generation_trace.append(dict(split_type='EEPath' if count else 'EE',start=a,end=b,path=[[p.x,p.y] for p in nodes]))
    with transactions(),patch.object(B,'AddRandomFace',split):
        return B.BuildRandomMap(n,1,1,seed)
