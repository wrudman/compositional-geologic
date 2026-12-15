"""Add native background regions only while preserving an exact task instance."""
from unittest.mock import patch
import numpy as np
import math,json
import BuildRandomMap as B,Split,FinalizeFaces,GraphCheck,Graph
from trial_native_transactions_Dec11 import transactions,guarded,snapshot,restore
from contact_background_proposals_Dec11 import split_background
from taxonomy_geometry_20261112 import MapView
from generate_all_simple_review_Nov26 import read_specs,stream
from generate_balanced_dataset_Dec04 import extra_controls

def fixed_n(builder,n,seed,tier,request):
 rng=np.random.default_rng(seed);original=B.BuildRandomMap;specs=read_specs();cid=request['condition_id'];p=request['property_level'];f=request['feature_level']
 def refresh():
  FinalizeFaces.vertices=Split.vertices;FinalizeFaces.edges=Split.edges;FinalizeFaces.faces=Split.faces;FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
  V=MapView(m);V.seed=seed;V.global_condition='unclassified'
  V.intersection_answer_category_targets={(cid,p,f):None};V.c099_answer_count_targets={(p,f):None}
  if request.get('_target_category') is not None:
   value=json.loads(request['_target_category'])
   if cid in {'C-057','C-120'}:V.intersection_answer_category_targets[cid,p,f]=value
   if cid=='C-099':V.c099_answer_count_targets[p,f]=value
  return V
 guide_line=None;guide_origin=None
 def valid_task():
  nonlocal guide_line,guide_origin
  V=refresh()
  if cid=='C-060':
   from task_subset_guidance_Dec13 import groups
   return next(groups(V,p,f),None) is not None
  graph={'bounds':[1,1],'vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in V.m.vertices]}
  item=next((x for x in stream(V,specs,{cid:[(p,f)]}) if extra_controls(x,graph)),None)
  if item is not None and item['question_inputs'].get('source_edge'):
   vs={v.num:v.p for v in V.m.vertices};a,b=[vs[i] for i in item['question_inputs']['source_edge']];guide_line=(b.x-a.x,b.y-a.y);guide_origin=(a.x,a.y)
  return item is not None
 def parallel_proposal(face,path=False,bends=2):
  if guide_line is None:return split_background(face,path=path,bends=bends)
  dx,dy=guide_line;length=math.hypot(dx,dy);dx/=length;dy/=length;nx,ny=-dy,dx
  projections=[nx*v.p.x+ny*v.p.y for v in face.vertices];c=float(rng.uniform(min(projections)+.12*(max(projections)-min(projections)),max(projections)-.12*(max(projections)-min(projections))))
  hits=[]
  for edge in face.edges:
   a,b=edge.tail.p,edge.head.p;u0=nx*a.x+ny*a.y;u1=nx*b.x+ny*b.y
   if abs(u1-u0)<1e-10:continue
   t=(c-u0)/(u1-u0)
   if .05<t<.95:
    point=Graph.Vector(a.x+t*(b.x-a.x),a.y+t*(b.y-a.y));hits.append((dx*point.x+dy*point.y,edge,point))
  hits.sort(key=lambda z:z[0])
  if len(hits)<2:return False
  j=int(rng.integers(len(hits)-1));_,ea,pa=hits[j];_,eb,pb=hits[j+1]
  if not path:return Split.SplitFaceEE(face,ea,pa,eb,pb)
  amp=.02+.01*float(rng.random());nodes=[Graph.Vector(pa.x+(pb.x-pa.x)*j/(bends+1)+nx*amp*(-1)**j,pa.y+(pb.y-pa.y)*j/(bends+1)+ny*amp*(-1)**j) for j in range(1,bends+1)]
  return Split.SplitFaceEEPath(face,ea,eb,pa,pb,nodes)
 def build(core_n,*args,**kwargs):
  if core_n>n:raise ValueError('protected_core_exceeds_N')
  core_add=B.AddRandomFace;steps=0;checked=False
  def add(*a,**kw):
   nonlocal steps,checked
   if steps<core_n-1:core_add(*a,**kw);steps+=1;return
   if not checked:
    if not valid_task():raise ValueError('core_has_no_matching_task')
    checked=True
   native_successes=0
   for attempt in range(70):
    fs=sorted([face for face in Split.faces if face.bounded],key=lambda z:-z.area)[:8];face=fs[int(rng.integers(len(fs)))];iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices);remaining=n-1-steps;budget=round(2.5*n)-iv
    bends=max(1,min(5,round(budget/max(1,remaining))-1));path=tier=='complex' and budget>remaining*1.4
    saved=snapshot()
    def proposal(face,path=False):
     if guide_line is not None:
      dx,dy=guide_line;projections=[dx*(v.p.y-guide_origin[1])-dy*(v.p.x-guide_origin[0]) for v in face.vertices]
      off_source=min(projections)>1e-9 or max(projections)<-1e-9
      if off_source or attempt%4==3:return split_background(face,path=path,bends=bends)
     return parallel_proposal(face,path=path,bends=bends)
    if guarded(proposal,face,path):
     native_successes+=1
     if valid_task():
      B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'native padding with exact task preservation'});steps+=1;return
    restore(saved)
   raise ValueError(f'no_task_preserving_background_split:{steps+1}/{n}:native={native_successes}')
  with patch.object(B,'AddRandomFace',add):return original(n,*args,**kwargs)
 with transactions(),patch.object(B,'BuildRandomMap',build):return builder()
