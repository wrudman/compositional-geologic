"""Divide a point-contact target into two native faces, preserving their union."""
import json
from pathlib import Path
import numpy as np
import Graph, Split, BuildRandomMap as B, FinalizeFaces
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions, snapshot, restore, validate_active

def make_map(seed,n,tier,request,variant=0):
    np.random.seed(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    reference=next(f for f in m.faces if f.bounded and f.letter==request['_source_inputs']['target_region'])
    remote=[f for f in m.faces if f.bounded and not set(reference.vertices).intersection(f.vertices)]
    if not remote:raise ValueError('missing_remote_face')
    target=remote[seed%len(remote)]
    operations=[B.RandomlySplitEE,B.RandomlySplitVE,B.RandomlySplitVV]
    if tier=='complex':
        operations=[B.RandomlySplitEEPath,B.RandomlySplitVEPath]+operations
    original=set(m.faces)
    with transactions():
        for index in range(24):
            saved=snapshot()
            operation=operations[(index+seed)%len(operations)]
            try:
                if operation(target) and validate_active():
                    daughters=set(Split.faces)-original
                    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
                    iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
                    if len(daughters)==2 and min(f.area for f in daughters)>=.008 and (tier=='simple' or abs(iv-2.5*n)<=1):
                        m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
                        m.source_face_origins={reference.letter:reference}
                        m.source_inputs=request['_source_inputs']
                        m.generation_trace=[*graph.get('generation_trace',[]),dict(split_type=operation.__name__,source_graph=request['_source_graph'],source_target=request['_source_inputs']['target_region'])]
                        return m
            except (IndexError,AssertionError,ValueError,ZeroDivisionError):
                pass
            restore(saved)
    raise ValueError('no_target_division_passing_tier')
