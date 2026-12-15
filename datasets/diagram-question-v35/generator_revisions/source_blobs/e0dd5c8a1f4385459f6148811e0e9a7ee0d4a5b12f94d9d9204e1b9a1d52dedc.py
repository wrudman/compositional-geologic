"""Retain seven consecutive locatable sides and fold the unused corner interface."""
import json
from pathlib import Path
import numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B
from trial_native_transactions_Dec11 import transactions
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    rows=json.loads(Path(request['_source_graph']).read_text())['generation_trace']
    index=int(np.argmax([np.linalg.norm(np.array(r['start'])-r['end']) for r in rows]))
    steps=[r for j,r in enumerate(rows) if j!=index]+[rows[index]]
    stage=0
    def divide(*args):
        nonlocal stage
        row=steps[stage];a,b=map(np.array,(row['start'],row['end']))
        delta=b-a;normal=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
        face=face_at(*((a+b)/2));ea,eb=edge_at(face,a),edge_at(face,b)
        path=[]
        if stage==3:
            k=int(rng.choice([12,13]));amp=rng.uniform(.026,.046)
            path=[tuple(a+t*delta+(0. if i in (0,k-1) else (-1)**i*amp)*normal) for i,t in enumerate(np.linspace(.23,.77,k))]
        va,vb=Graph.Vector(*a),Graph.Vector(*b)
        ok=Split.SplitFaceEEPath(face,ea,eb,va,vb,[Graph.Vector(*z) for z in path]) if path else Split.SplitFaceEE(face,ea,va,eb,vb)
        if not ok:raise ValueError(f'corner_cut_{stage}')
        B.generation_trace.append(dict(split_type='EEPath' if path else 'EE',start=row['start'],end=row['end'],path=path));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
