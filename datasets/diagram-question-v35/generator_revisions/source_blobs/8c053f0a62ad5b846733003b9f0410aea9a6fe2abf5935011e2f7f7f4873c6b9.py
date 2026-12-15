"""Native eight-sector hubs with distributed detail and unconstrained outer padding."""
from pathlib import Path
import json,math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split,FinalizeFaces
from trial_native_transactions_Dec11 import transactions,snapshot,restore,guarded
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n,tier,request,variant=0):
 if n<8:raise ValueError('eight_incident_sectors_need_eight_regions')
 rng=np.random.default_rng(seed);cx,cy=rng.uniform(.47,.53,2);top=float(rng.uniform(.44,.56));bottom=float(rng.uniform(.44,.56));step=0
 plans=[('EE',(0,cy),(1,cy),(.5,.6)),('VE',(0,1),(cx,cy),(.4,.9)),('VV',(cx,cy),(1,1),(.9,.9)),('VE',(cx,cy),(top,1),(.5,.9)),('VV',(0,0),(cx,cy),(.3,.1)),('VV',(cx,cy),(1,0),(.9,.1)),('VE',(cx,cy),(bottom,0),(.5,.1))]
 def vec(p):return Graph.Vector(*p)
 def add(*a,**k):
  nonlocal step
  kind,aa,bb,probe=plans[step];f=face_at(*probe)
  if kind=='EE':ok=Split.SplitFaceEE(f,edge_at(f,aa),vec(aa),edge_at(f,bb),vec(bb))
  elif kind=='VV':ok=Split.SplitFaceVV(f,vertex_at(aa),vertex_at(bb))
  else:ok=Split.SplitFaceVE(f,vertex_at(aa),edge_at(f,bb),vec(bb))
  if not ok:raise ValueError('native_eight_sector_step_'+str(step))
  B.generation_trace.append(dict(split_type=kind,sampling_policy='native eight-sector interior hub'));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(8,1,1,seed)
 hub=min(m.vertices,key=lambda v:math.hypot(v.p.x-cx,v.p.y-cy));iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 core_n=8
 if request['condition_id']=='C-079':
  if n<9:raise ValueError('eight_sector_order_needs_distractor')
  success=False
  with transactions():
   for attempt in range(70):
    face=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)[attempt%8];saved=snapshot()
    if guarded(lambda face,path=False:split_background(face,path=False),face,False) and len(hub.outarcs)==8:
     success=True;break
    restore(saved)
  if not success:raise ValueError('hub_distractor_cap_failed')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='native nonincident distractor cap'))
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace);core_n=9
 if tier=='complex':
  import generate_full_dataset_Dec12 as G
  from certify_native_task_proposal_v95_Dec14 import certify
  from constructive_native_retessellate_v95_Dec14 import make_map as enrich
  if not certify(m,seed,request):raise ValueError('hub_has_no_matching_task')
  source=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_fan.json');path.write_text(json.dumps(G.graph_of(m)))
  rr=dict(request,_source_graph=str(path),_source_item_id='eight_sector_core_'+str(seed),_source_inputs=source['question_inputs'],_source_evidence=source.get('evidence',{}),_complex_min_iv=math.ceil(2.5*core_n-1))
  m=enrich(seed+23,core_n,'complex',rr,variant)
  hub=next(v for v in m.vertices if v.num==hub.num)
 Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
 lower=max(math.ceil(2.5*n-1-1e-9),int(request.get('_complex_min_iv',0))) if tier=='complex' else 0;upper=math.floor(2.5*n+1) if tier=='complex' else int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)))
 with transactions():
  while len([f for f in Split.faces if f.bounded])<n:
   remaining=n-len([f for f in Split.faces if f.bounded]);success=False;faces=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)
   for attempt in range(100):
    face=faces[(attempt//3)%min(6,len(faces))];gain=max(0,round((max(lower,round(2.5*n))-iv())/remaining)) if tier=='complex' else 0;k=max(0,min(4,gain-2));saved=snapshot()
    def proposal(face,path=False):return split_background(face,path=bool(k),bends=k)
    if guarded(proposal,face,bool(k)):
     new_iv=iv()
     if len(hub.outarcs)==8 and new_iv<=upper and (remaining>1 or new_iv>=lower):
      B.generation_trace.append(dict(split_type='EEPath' if k else 'EE',sampling_policy='native hub-preserving outer region split'));success=True;break
    restore(saved)
   if not success:raise ValueError('hub_outer_padding_failed')
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace)
 if not lower<=iv()<=upper:raise ValueError('hub_vertex_target_not_reached')
 return result
