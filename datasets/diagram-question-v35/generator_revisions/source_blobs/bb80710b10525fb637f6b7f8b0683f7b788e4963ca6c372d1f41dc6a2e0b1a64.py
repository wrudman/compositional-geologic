"""Grow edge-neighbor count away from a clear point-only exit line."""
import math,json,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces
from constructive_large_exit_core_v18_Dec13 import make_core
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from taxonomy_geometry_20261112 import MapView,xy
from generate_all_simple_review_Nov26 import stream,read_specs
from generate_balanced_dataset_Dec04 import extra_controls
from native_crossing_refinement_v5_Dec13 import refine
from existing_map_padding_v11_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 cid,p,feat=[request[z] for z in ['condition_id','property_level','feature_level']]
 if cid!='C-120' or request.get('_target_category')!='"none"':raise ValueError('exit_caps_requires_C120_none')
 rng=np.random.default_rng(seed);specs=read_specs()
 def refresh():
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace);V=MapView(m);V.seed=seed;V.global_condition='unclassified';V.intersection_answer_category_targets={(cid,2,k):'none' for k in range(2,7)};return m,V
 def candidates(V,k):
  graph=dict(bounds=[1,1],vertices=[dict(id=v.num,x=v.p.x,y=v.p.y) for v in V.m.vertices])
  return [x for x in stream(V,specs,{cid:[(2,k)]}) if extra_controls(x,graph)]
 with transactions():
  core=make_core(seed,'none');m,V=refresh();xs=candidates(V,2)
  if not xs:raise ValueError('exit_cap_core_has_no_clear_none_task')
  item=xs[int(rng.integers(len(xs)))];target_label=item['question_inputs']['target_region'];target=V.by[target_label];source=set(item['question_inputs']['source_edge']);count=2
  while count<int(feat):
   target_label=target.letter;shared=[e for e in target.edges if e.reverse.leftFace.bounded and {e.tail.num,e.head.num}!=source];shared.sort(key=lambda e:-math.dist(xy(e.tail),xy(e.head)));success=False;native_successes=0;proposals=0;task_successes=0
   for attempt in range(100):
    e=shared[attempt%len(shared)];face=e.reverse.leftFace;t=float(rng.uniform(.35,.65));pa=Graph.Vector(e.tail.p.x+t*(e.head.p.x-e.tail.p.x),e.tail.p.y+t*(e.head.p.y-e.tail.p.y));vx,vy=e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y;length=math.hypot(vx,vy)
    # A target boundary's reverse edge has the outside face on its left.
    dx,dy=vy/length,-vx/length;theta=float(rng.uniform(-.3,.3));dx,dy=dx*math.cos(theta)-dy*math.sin(theta),dx*math.sin(theta)+dy*math.cos(theta);hits=[]
    for end_edge in face.edges:
     if end_edge is e.reverse:continue
     a,b=end_edge.tail.p,end_edge.head.p;ex,ey=b.x-a.x,b.y-a.y;den=ex*dy-ey*dx
     if abs(den)<1e-10:continue
     u=((pa.x-a.x)*dy-(pa.y-a.y)*dx)/den
     if .08<u<.92:
      q=Graph.Vector(a.x+u*ex,a.y+u*ey);distance=(q.x-pa.x)*dx+(q.y-pa.y)*dy
      if distance>.08:hits.append((distance,end_edge,q))
    if not hits:continue
    _,eb,pb=min(hits,key=lambda z:z[0]);saved=snapshot();proposals+=1
    try:
     if Split.SplitFaceEE(face,e.reverse,pa,eb,pb) and validate_active():
      native_successes+=1;trial,W=refresh();valid=candidates(W,count+1)
      valid=[x for x in valid if x['question_inputs']['target_region']==target.letter]
      if valid:
       B.generation_trace.append(dict(split_type='EE',sampling_policy='grow edge-neighbors while preserving clear point-only exit caps',neighbor_count_before=count,neighbor_count_after=count+1));m,V=trial,W;item=valid[int(rng.integers(len(valid)))];count+=1;success=True;break
    except (ValueError,AssertionError,AttributeError,IndexError):pass
    restore(saved);m,V=refresh();target_label=target.letter;shared=[z for z in target.edges if z.reverse.leftFace.bounded and {z.tail.num,z.head.num}!=source];shared.sort(key=lambda z:-math.dist(xy(z.tail),xy(z.head)))
   if not success:raise ValueError(f'no_clear_none_preserving_edge_neighbor_split:count={count}:proposals={proposals}:native={native_successes}')
  if int(p)>2:m=refine(m,request,seed)
  return pad_existing(m,n,seed,tier,request)
