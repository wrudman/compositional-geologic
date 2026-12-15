"""Grow a validated native core to the next region count with unchanged task filters."""
from pathlib import Path
import json,numpy as np
import Graph,Split,BuildRandomMap as B
from load_native_graph_Dec04 import load
from existing_map_padding_v219_Dec14 import pad_existing
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 np.random.seed(seed);graph=json.loads(Path(request['_source_graph']).read_text()); 
 for vertex in graph['vertices']:vertex['x']=graph['bounds'][0]-vertex['x']
 for region in graph['regions']:
  region['vertex_ids'].reverse()
  region['corner_vertex_ids'].reverse()
 graph.setdefault('generation_trace',[]).append(dict(split_type='horizontal_reflection',axis='x'))
 m=load(graph);Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces;Graph.vertexNum=max(v.num for v in m.vertices)+1;Graph.faceNum=max(f.num for f in m.faces)+1
 if len([f for f in m.faces if f.bounded])>=n:raise ValueError('growth_source_not_smaller')
 for f in m.faces:f._origin_label=f.letter
 B.generation_trace=list(graph.get('generation_trace',[]));B.generation_trace.append(dict(split_type='source_native_graph',source_graph=request['_source_graph'],source_item=request.get('_source_item_id')))
 with transactions():m=pad_existing(m,n,seed,tier,request)
 m.generation_trace=list(B.generation_trace);m.source_face_origins={f._origin_label:f for f in m.faces if f.bounded and hasattr(f,'_origin_label')};m.source_inputs=request['_source_inputs'];return m
