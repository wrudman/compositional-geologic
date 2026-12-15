"""Preserve seven separated centroid distances while shaping their bottom interfaces."""
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    g=json.loads(Path(request['_source_graph']).read_text())
    xs=sorted({round(v['x'],10) for v in g['vertices'] if 0<v['x']<1})
    if len(xs)!=6:raise ValueError('expected_seven_intervals')
    bounds=np.array([0.,*xs,1.])
    extra=np.zeros(7,dtype=int)
    for _ in range(10):
        extra[np.argmax(np.diff(bounds)*rng.uniform(.92,1.08,7)/(extra+1))]+=1
    nodes=[]
    for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
        for t in np.linspace(a,b,extra[j]+2)[1:-1]:nodes.append(float(t))
        if j<6:nodes.append(b)
    sign=rng.choice([-1,1])
    bottom=[(x,.76+sign*(-1)**j*rng.uniform(.018,.030)) for j,x in enumerate(nodes)]
    anchors=[z for z in bottom if z[0] in xs]
    stage=0
    def divide(*args):
        nonlocal stage
        if stage==0:a,b=(0.,.76),(1.,.76);face=face_at(.5,.5);path=bottom
        elif stage==1:a,b=(0.,.89),(1.,.89);face=face_at(.5,.9);path=[]
        else:
            a=anchors[stage-2];b=(a[0],.89);face=face_at(a[0],.825);path=[]
        va,vb=Graph.Vector(*a),Graph.Vector(*b);eb=edge_at(face,b)
        if stage>=2:ok=Split.SplitFaceVE(face,vertex_at(a),eb,vb)
        elif path:ok=Split.SplitFaceEEPath(face,edge_at(face,a),eb,va,vb,[Graph.Vector(*z) for z in path])
        else:ok=Split.SplitFaceEE(face,edge_at(face,a),va,eb,vb)
        if not ok:raise ValueError(f'centroid_band_{stage}')
        B.generation_trace.append(dict(split_type='VE' if stage>=2 else 'EEPath' if path else 'EE',start=a,end=b,path=path));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
