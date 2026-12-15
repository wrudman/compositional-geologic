"""Native convex shared-edge candidates with a retained non-neighbor distractor."""
from pathlib import Path
from unittest.mock import patch
import numpy as np,math,json
import Graph,Split,BuildRandomMap as B,FinalizeFaces
from constructive_HK_contact_examples_Nov27 import face_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore,guarded
from contact_background_proposals_Dec11 import split_background
from taxonomy_geometry_20261112 import MapView
from existing_map_padding_v103_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 k=int(request['property_level'])
 if request['condition_id']!='C-118' or k not in (4,6) or n<k+2:raise ValueError('midpoint_core_requires_distinct_shared_neighbors_and_distractor')
 rng=np.random.default_rng(seed);angles=np.arange(k)*2*math.pi/k+rng.uniform(-.08,.08,k)+float(rng.uniform(0,2*math.pi));center=np.array([.5,.5])+rng.uniform(-.025,.025,2);radius=float(rng.uniform(.27,.33));points=[center+radius*np.array([math.cos(a),math.sin(a)]) for a in angles];probe=np.mean(points,axis=0);order=list(range(k));rng.shuffle(order);step=0
 def add(*args,**kwargs):
  nonlocal step
  j=order[step];pa,pb=points[j],points[(j+1)%k];d=pb-pa;face=face_at(*probe);hits=[]
  for e in face.edges:
   a=np.array([e.tail.p.x,e.tail.p.y]);v=np.array([e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y]);den=v[0]*d[1]-v[1]*d[0]
   if abs(den)<1e-10:continue
   t=((pa[0]-a[0])*d[1]-(pa[1]-a[1])*d[0])/den
   if 1e-7<t<1-1e-7:
    q=a+t*v;hits.append((float(np.dot(q,d)),e,Graph.Vector(*q)))
  hits.sort(key=lambda z:z[0])
  if len(hits)!=2 or not Split.SplitFaceEE(face,hits[0][1],hits[0][2],hits[1][1],hits[1][2]):raise ValueError('native_midpoint_support_line_failed')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='native convex midpoint comparison core',support_index=j));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(k+1,1,1,seed)
 target=face_at(*probe);success=False
 with transactions():
  for attempt in range(80):
   fs=sorted([f for f in Split.faces if f.bounded and f is not target],key=lambda f:-f.area);face=fs[attempt%len(fs)];saved=snapshot()
   if guarded(lambda face,path=False:split_background(face,path=False),face,False):
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);mm=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));V=MapView(mm)
    if target in V.fs and len(V.edge_ns[target])==k and set(V.fs)-V.edge_ns[target]-{target}:success=True;break
   restore(saved)
 if not success:raise ValueError('native_midpoint_distractor_failed')
 B.generation_trace.append(dict(split_type='EE',sampling_policy='native non-neighbor distractor'))
 m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace)
 with transactions():m=pad_existing(m,n,seed,'simple',request)
 if tier=='simple':return m
 import generate_full_dataset_Dec12 as G
 from certify_native_task_proposal_v95_Dec14 import certify
 from constructive_native_retessellate_v107_Dec14 import make_map as enrich
 if not certify(m,seed,request):raise ValueError('midpoint_simple_core_has_no_valid_task')
 x=m.certified_task_proposals[0];folder=G.OUT/'native_cores';folder.mkdir(exist_ok=True);path=folder/(str(seed)+'_midpoint.json');path.write_text(json.dumps(G.graph_of(m)))
 rr=dict(request,_source_graph=str(path),_source_item_id='midpoint_core_'+str(seed),_source_inputs=x['question_inputs'],_source_evidence=x.get('evidence',{}))
 return enrich(seed+29,n,'complex',rr,variant)
