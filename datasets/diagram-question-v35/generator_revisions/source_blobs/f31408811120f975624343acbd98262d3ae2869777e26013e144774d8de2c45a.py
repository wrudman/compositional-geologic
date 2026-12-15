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
   a,b,probe=[(h1,(0,.30),(.1,.5)),(h2,(0,.70),(.1,.85)),(h1,(1,.12),(.85,.3)),(h2,(1,.72 if count==0 else .88),(.85,.7))][step-1];face=face_at(*probe);hub=vertex_at(a);edge=edge_at(face,b);ok=Split.SplitFaceVE(face,hub,edge,vec(b))
  else:
   FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));V=MapView(m);target=face_at(.39,.51);faces=sorted(V.point_ns[target],key=lambda z:z.num);ok=False
   for attempt in range(80):
    if not faces:break
    def sector_angle(face):
     for v in face.vertices:
      if min(math.dist((v.p.x,v.p.y),h1),math.dist((v.p.x,v.p.y),h2))>1e-8:continue
      rays=[(e.head.p.x-v.p.x,e.head.p.y-v.p.y) if e.tail is v else (e.tail.p.x-v.p.x,e.tail.p.y-v.p.y) for e in face.edges if e.tail is v or e.head is v]
      if len(rays)==2:
       a,b=rays;return math.acos(max(-1,min(1,(a[0]*b[0]+a[1]*b[1])/(math.hypot(*a)*math.hypot(*b)))))
     return 0
    faces.sort(key=sector_angle,reverse=True)
    face=faces[0] if attempt%4!=3 else faces[int(rng.integers(len(faces)))];hubs=[v for v in face.vertices if math.dist((v.p.x,v.p.y),h1)<1e-8 or math.dist((v.p.x,v.p.y),h2)<1e-8]
    if not hubs:continue
    hub=hubs[int(rng.integers(len(hubs)))];edges=[e for e in face.edges if e.tail is not hub and e.head is not hub]
    if not edges:continue
    edge=edges[int(rng.integers(len(edges)))];t=float(rng.uniform(.2,.8));b=Graph.Vector(edge.tail.p.x+t*(edge.head.p.x-edge.tail.p.x),edge.tail.p.y+t*(edge.head.p.y-edge.tail.p.y));saved=snapshot()
    if attempt%4!=3:
     rays=[(e.head.p.x-hub.p.x,e.head.p.y-hub.p.y) if e.tail is hub else (e.tail.p.x-hub.p.x,e.tail.p.y-hub.p.y) for e in face.edges if e.tail is hub or e.head is hub]
     if len(rays)==2:
      dx=sum(a/math.hypot(a,z) for a,z in rays);dy=sum(z/math.hypot(a,z) for a,z in rays)
      for candidate in edges:
       ex,ey=candidate.head.p.x-candidate.tail.p.x,candidate.head.p.y-candidate.tail.p.y;den=ex*dy-ey*dx
       if abs(den)<1e-10:continue
       t=((hub.p.x-candidate.tail.p.x)*dy-(hub.p.y-candidate.tail.p.y)*dx)/den
       if .05<t<.95:
        q=Graph.Vector(candidate.tail.p.x+t*ex,candidate.tail.p.y+t*ey)
        if (q.x-hub.p.x)*dx+(q.y-hub.p.y)*dy>0:edge,b=candidate,q;break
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
