"""Redistribute the complex-tier vertex budget along independently validated fan rays."""
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    rows=json.loads(Path(request['_source_graph']).read_text())['generation_trace']
    if len(rows)==8 and n==6:
        keep=sorted(rng.choice(range(1,8),4,replace=False))
        rows=[rows[0],*(rows[j] for j in keep)]
    if len(rows)!=n-1:raise ValueError('incorrect_fan_size')
    lens=np.array([np.linalg.norm(np.array(r['start'])-r['end']) for r in rows[1:]])
    counts=np.zeros(len(lens),dtype=int)
    active=lens>=np.quantile(lens,.35)
    goal=round(2.5*n)-len(rows[0]['path'])
    for _ in range(goal):
        j=np.argmax(active*lens*rng.uniform(.85,1.15,len(lens))/(counts+1))
        counts[j]+=1
    i=0
    def divide(*args):
        nonlocal i
        row=rows[i];a,b=map(np.array,(row['start'],row['end']))
        if i==0:
            face=face_at(.9,.5);path=row['path']
            ok=Split.SplitFaceSameEdgePath(face,edge_at(face,a),Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*v) for v in path])
        else:
            v=vertex_at(a);edge=None
            for face in v.faces:
                if face.bounded:
                    try:edge=edge_at(face,b);break
                    except ValueError:continue
            if edge is None:raise ValueError('missing_fan_edge')
            k=int(counts[i-1]);d=b-a;normal=np.array([-d[1],d[0]])/lens[i-1];ok=False
            for _ in range(55):
                if k==0:
                    path=[];ok=Split.SplitFaceVE(face,v,edge,Graph.Vector(*b));break
                ts=np.linspace(rng.uniform(.39,.50),rng.uniform(.78,.88),k) if k>1 else [.55]
                amp=rng.uniform(.019,.037);sign=rng.choice([-1.,1.])
                path=[tuple(a+t*d+normal*(0 if k>2 and j==0 else amp*sign*(-1)**j)) for j,t in enumerate(ts)]
                saved=snapshot()
                ok=Split.SplitFaceVEPath(face,v,edge,Graph.Vector(*b),[Graph.Vector(*z) for z in path])
                if ok:break
                restore(saved)
        if not ok:raise ValueError(f'curved_ray_{i}')
        B.generation_trace.append(dict(split_type='SameEdgePath' if i==0 else 'VEPath',start=a.tolist(),end=b.tolist(),path=path));i+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
