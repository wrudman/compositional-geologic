"""Refine actual crossed faces while preserving a valid exact neighbor task."""
import numpy as np
import Split,Graph,FinalizeFaces,BuildRandomMap as B,GraphCheck
from taxonomy_geometry_20261112 import MapView,xy
from generate_all_simple_review_Nov26 import read_specs,stream
from generate_balanced_dataset_Dec04 import extra_controls
from trial_native_transactions_Dec11 import snapshot,restore

def refine(m,request,seed):
 cid=request['condition_id'];goal=int(request['property_level']);neighbors=request['feature_level'];rng=np.random.default_rng(seed);specs=read_specs();desired=request.get('_target_category');import json
 category=json.loads(desired) if desired is not None else None
 def refresh():
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);mm=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));mm.generation_trace=list(B.generation_trace);return mm,MapView(mm)
 def candidates(V,k):
  V.seed=seed;V.global_condition='unclassified';V.extension_direction_targets={};V.intersection_answer_category_targets={(cid,k,neighbors):category if cid!='C-099' else None};V.c099_answer_count_targets={(k,neighbors):category if cid=='C-099' else None}
  graph=dict(bounds=[1,1],vertices=[dict(id=v.num,x=v.p.x,y=v.p.y) for v in V.m.vertices])
  return [x for x in stream(V,specs,{cid:[(k,neighbors)]}) if extra_controls(x,graph)]
 m,V=refresh();options=[]
 for k in range(2,goal+1):
  xs=candidates(V,k)
  if xs:options.append((k,xs))
 if not options:raise ValueError('no_clear_source_for_native_crossing_refinement')
 count,xs=max(options,key=lambda v:v[0]);item=xs[int(rng.integers(len(xs)))]
 while count<goal:
  if len(V.fs)>=20:raise ValueError('crossing_refinement_exceeds_N20')
  target=V.by[item['question_inputs']['target_region']];source=item['question_inputs']['source_edge'];vertices={v.num:v for v in m.vertices};a,b=[xy(vertices[z]) for z in source];dx,dy=b[0]-a[0],b[1]-a[1];target_vertices=set(V.bound[target]);seq,_=V.line(a,b);faces=sorted((f for f in set(seq) if f is not target and f.area>.025),key=lambda f:f.num);accepted=False
  for attempt in range(100):
   if not faces:break
   face=faces[int(rng.integers(len(faces)))];edges=[e for e in face.edges if e.reverse.leftFace is not target]
   if len(edges)<2:continue
   ea,eb=[edges[j] for j in rng.choice(len(edges),2,replace=False)];ta,tb=rng.uniform(.15,.85,2);pa=Graph.Vector(ea.tail.p.x+ta*(ea.head.p.x-ea.tail.p.x),ea.tail.p.y+ta*(ea.head.p.y-ea.tail.p.y));pb=Graph.Vector(eb.tail.p.x+tb*(eb.head.p.x-eb.tail.p.x),eb.tail.p.y+tb*(eb.head.p.y-eb.tail.p.y))
   if (dx*(pa.y-a[1])-dy*(pa.x-a[0]))*(dx*(pb.y-a[1])-dy*(pb.x-a[0]))>=-1e-10:continue
   saved=snapshot()
   try:
    if Split.SplitFaceEE(face,ea,pa,eb,pb):
     trial,W=refresh();valid=candidates(W,count+1)
     if valid and GraphCheck.GraphCheck(trial.vertices,trial.edges,trial.faces):
      B.generation_trace.append(dict(split_type='EE',sampling_policy='native exact-task crossing refinement',crossed_count_before=count,crossed_count_after=count+1));m,V=trial,W;item=valid[int(rng.integers(len(valid)))];count+=1;accepted=True;break
   except (ValueError,AssertionError,IndexError,AttributeError,ZeroDivisionError):pass
   restore(saved);m,V=refresh();target_vertices=set(V.bound[target]);seq,_=V.line(a,b);faces=sorted((f for f in set(seq) if f is not target and f.area>.025),key=lambda f:f.num)
  if not accepted:raise ValueError('no_task_preserving_crossing_refinement')
 m.generation_trace=list(B.generation_trace);return m
