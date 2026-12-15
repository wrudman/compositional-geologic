"""New fixed-N geometry through native split and simple-boundary union operations.
All new paths pass the original native split checks; final task/global checks remain upstream.
"""
from pathlib import Path
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

TOPOLOGICAL={'C-003','C-009','C-012','C-055','C-057','C-060','C-097','C-098','C-099','C-100','C-101','C-102','C-120','C-123'}
from constructive_native_straighten_v63_Dec14 import merge_cleanup,collapse_collinear
def make_map(seed,n,tier,request,variant=0):
 np.random.seed(seed);rng=np.random.default_rng(seed);graph=json.loads(Path(request['_source_graph']).read_text());m=load(graph);Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces;Graph.vertexNum=max(v.num for v in m.vertices)+1;Graph.faceNum=max(f.num for f in m.faces)+1
 if len([f for f in m.faces if f.bounded])not in range(n+1,n+4):raise ValueError('coarsening_source_not_adjacent')
 B.generation_trace=list(graph.get('generation_trace',[]));B.generation_trace.append(dict(split_type='source_native_graph',source_graph=request['_source_graph'],source_item=request.get('_source_item_id')))
 for f in Split.faces:f._origin_label=f.letter
 inputs=request['_source_inputs'];evidence=request.get('_source_evidence',{});cid=request['condition_id'];protected_vertices=set();labels=set()
 def visit(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():visit(v,k)
  elif isinstance(value,(list,tuple)):
   for v in value:visit(v,key)
  elif isinstance(value,int) and ('edge' in key or 'vert' in key):protected_vertices.add(value)
  elif isinstance(value,str) and any(f.letter==value for f in Split.faces if f.bounded):labels.add(value)
 visit(inputs)
 if cid=='C-113':labels.update(evidence.get('edge_counts',{}))
 visit(evidence.get('crossed_regions',[]));protected_faces={face for face in Split.faces if face.bounded and face.letter==inputs['target_region']}
 original_target=next(iter(protected_faces))
 source_segments=[];points_by_id={v.num:v.p for v in Split.vertices}
 def edge_hints(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():edge_hints(v,k)
  elif isinstance(value,(list,tuple)):
   if 'edge' in key and len(value)==2 and all(isinstance(v,int) and v in points_by_id for v in value):source_segments.append(tuple(points_by_id[v] for v in value))
   else:
    for v in value:edge_hints(v,key)
 edge_hints(inputs)
 def on_source(e):
  for a,b in source_segments:
   dx,dy=b.x-a.x,b.y-a.y;d2=dx*dx+dy*dy
   if all(abs(dx*(v.p.y-a.y)-dy*(v.p.x-a.x))<1e-9 and -1e-9<=(v.p.x-a.x)*dx+(v.p.y-a.y)*dy<=d2+1e-9 for v in (e.tail,e.head)):return True
  return False
 from taxonomy_geometry_20261112 import MapView
 V=MapView(m);query_faces={f for f in V.fs if f.letter in {v for v in inputs.values() if isinstance(v,str)}}
 for value in inputs.values():
  if isinstance(value,list):query_faces.update(V.by[v] for v in value if isinstance(v,str) and v in V.by)
 lower=max(math.ceil(2.5*n-1-1e-9),int(request.get('_complex_min_iv',0))) if tier=='complex' else 0;upper=math.floor(2.5*n+1+1e-9) if tier=='complex' else int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)));iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 def search(depth):
  if depth==0:
   if not lower<=iv()<=upper:return False
   from certify_native_task_proposal_v95_Dec14 import certify
   candidate=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));candidate.generation_trace=list(B.generation_trace);candidate.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};candidate.source_inputs=inputs
   updated=MapView(candidate)
   a,b=[(points_by_id[z].x,points_by_id[z].y) for z in inputs['source_edge']]
   crossed=set(updated.line(a,b)[0])
   neighbors=updated.all_ns[original_target]
   if len(crossed)!=request['property_level'] or len(neighbors)!=request['feature_level'] or not neighbors<=crossed:return False
   from line_crossing_quality import assess_crossed_regions
   return assess_crossed_regions({face.letter:updated.points[face] for face in crossed},a,b,1)['acceptable']
  if iv()<lower:return False
  options=[];seen=set()
  for a in Split.faces:
   if not a.bounded or a in protected_faces:continue
   for edge in a.edges:
    b=edge.reverse.leftFace
    if not b.bounded or b in protected_faces or frozenset((id(a),id(b))) in seen:continue
    seen.add(frozenset((id(a),id(b))));shared=[e for e in a.edges if e.reverse.leftFace is b]
    if any(on_source(e) or e.tail.num in protected_vertices or e.head.num in protected_vertices for e in shared):continue
    # Old query membership is a proposal hint, not a frozen task filter.
    expected=len({v for e in shared for v in (e.tail,e.head) if len(v.outarcs)==2 and 1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8});score=-abs(iv()-expected-(lower if tier=='complex' else upper))+2.*float(rng.random());options.append((score,a,b))
  options.sort(key=lambda x:-x[0])
  for _,a,b in options[:35]:
   saved=snapshot()
   try:
    merge_cleanup(a,b);collapse_collinear(protected_vertices);FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    if GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces) and search(depth-1):return True
   except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):pass
   restore(saved)
  return False
 with transactions():
  if not search(len([f for f in Split.faces if f.bounded])-n):raise ValueError('no_native_multi_N_coarsening')
 B.generation_trace.append(dict(split_type='native_background_unions',sampling_policy='multi-N coarsening with protected task core',target_N=n))
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);result.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};result.source_inputs=inputs;return result
