"""Native two-junction source cores with independently split point-contact sectors."""
import math,json,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph,FinalizeFaces
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from taxonomy_geometry_20261112 import MapView
from native_crossing_refinement_v5_Dec13 import refine
from existing_map_padding_v5_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 rng=np.random.default_rng(seed);cid,p,f=[request[z] for z in ['condition_id','property_level','feature_level']]
 if cid!='C-099' or f not in (2,4,7):raise ValueError('two_hub_requires_point_contact_extension_task')
 count=json.loads(request['_target_category']) if request.get('_target_category') is not None else variant%3
 if count not in (0,1,2):raise ValueError('two_hub_answer_count_supported_0_1_2')
 h1=(.40+float(rng.uniform(-.015,.015)),.30);h2=(.60+float(rng.uniform(-.015,.015)),.70);bottom=(.02 if count==2 else h1[0],0);top=(.98 if count==0 else h2[0],1);step=0;core_n=int(f)+4
 def vec(z):return Graph.Vector(*z)
 def detail(a,b,amount):
  dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);amp=min(.04,length*.07)
  return [Graph.Vector(a.x+dx*t-dy/length*amp*(-1)**j,a.y+dy*t+dx/length*amp*(-1)**j) for j,t in enumerate(np.linspace(1/(amount+1),amount/(amount+1),amount))]
 def add(*args,**kwargs):
  nonlocal step
  if step==0:
   face=face_at(.5,.5);ok=Split.SplitFaceEEPath(face,edge_at(face,bottom),edge_at(face,top),vec(bottom),vec(top),[vec(h1),vec(h2)])
  elif step<5:
   a,b,probe=[(h1,(0,.30),(.1,.5)),(h2,(0,.70),(.1,.85)),(h1,(1,.12),(.85,.3)),(h2,(1,.88),(.85,.7))][step-1];face=face_at(*probe);hub=vertex_at(a);edge=edge_at(face,b);ok=Split.SplitFaceVE(face,hub,edge,vec(b))
  else:
   FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));V=MapView(m);target=face_at(.39,.51);faces=sorted(V.point_ns[target],key=lambda z:z.num);ok=False
   for attempt in range(80):
    if not faces:break
    face=faces[int(rng.integers(len(faces)))];hubs=[v for v in face.vertices if math.dist((v.p.x,v.p.y),h1)<1e-8 or math.dist((v.p.x,v.p.y),h2)<1e-8]
    if not hubs:continue
    hub=hubs[int(rng.integers(len(hubs)))];edges=[e for e in face.edges if e.tail is not hub and e.head is not hub]
    if not edges:continue
    edge=edges[int(rng.integers(len(edges)))];t=float(rng.uniform(.2,.8));b=Graph.Vector(edge.tail.p.x+t*(edge.head.p.x-edge.tail.p.x),edge.tail.p.y+t*(edge.head.p.y-edge.tail.p.y));saved=snapshot()
    bends=2 if tier=='complex' and variant%2 else 0
    try:ok=Split.SplitFaceVEPath(face,hub,edge,b,detail(hub.p,b,bends)) if bends else Split.SplitFaceVE(face,hub,edge,b)
    except (ValueError,AssertionError,IndexError):ok=False
    if ok and validate_active():break
    restore(saved);ok=False
  if not ok:raise ValueError('native_two_hub_core_rejected_at_'+str(step))
  B.generation_trace.append(dict(split_type='EEPath' if step==0 else 'VE',sampling_policy='native two-hub source and point-neighbor fan',core_step=step));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):core=B.BuildRandomMap(core_n,1,1,seed)
 with transactions():
  if int(p)>2:core=refine(core,request,seed)
  return pad_existing(core,n,seed,tier,request)
