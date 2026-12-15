"""Native two-junction source cores with independently split point-contact sectors."""
import math,json,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph,FinalizeFaces
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from taxonomy_geometry_20261112 import MapView
from native_crossing_refinement_v5_Dec13 import refine
from existing_map_padding_v11_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 rng=np.random.default_rng(seed);cid,p,f=[request[z] for z in ['condition_id','property_level','feature_level']]
 if cid!='C-099' or f not in (2,4,7):raise ValueError('two_hub_requires_point_contact_extension_task')
 count=json.loads(request['_target_category']) if request.get('_target_category') is not None else variant%3
 if count not in (0,1,2):raise ValueError('two_hub_answer_count_supported_0_1_2')
 h1=(.40+float(rng.uniform(-.015,.015)),.30);h2=(.60+float(rng.uniform(-.015,.015)),.70);bottom=(.02 if count==2 else h1[0],0);top=(.98 if count==0 else h2[0],1);step=0;core_n=int(f)+4;fan_plan=[]
 def vec(z):return Graph.Vector(*z)
 def detail(a,b,amount):
  dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);amp=min(.04,length*.07)
  return [Graph.Vector(a.x+dx*t-dy/length*amp*(-1)**j,a.y+dy*t+dx/length*amp*(-1)**j) for j,t in enumerate(np.linspace(1/(amount+1),amount/(amount+1),amount))]
 def native_ve(face,hub,edge,point):
  if tier!='complex':return Split.SplitFaceVE(face,hub,edge,point)
  current=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices);remaining=n-len([f for f in Split.faces if f.bounded]);ends=int(1e-8<point.x<1-1e-8 and 1e-8<point.y<1-1e-8);bends=max(0,min(5,round((round(2.5*n)-current)/max(1,remaining))-ends));length=math.hypot(point.x-hub.p.x,point.y-hub.p.y)
  if bends and length/(bends+1)<.06:bends=max(0,int(length/.06)-1)
  for amount in range(bends,0,-1):
   for phase in (1,-1):
    nodes=detail(hub.p,point,amount)
    if phase<0:
     dx,dy=point.x-hub.p.x,point.y-hub.p.y
     nodes=[Graph.Vector(2*(hub.p.x+dx*(j+1)/(amount+1))-q.x,2*(hub.p.y+dy*(j+1)/(amount+1))-q.y) for j,q in enumerate(nodes)]
    saved=snapshot()
    if Split.SplitFaceVEPath(face,hub,edge,point,nodes):return True
    restore(saved)
  return Split.SplitFaceVE(face,hub,edge,point)
 def add(*args,**kwargs):
  nonlocal step
  if step==0:
   face=face_at(.5,.5);ok=Split.SplitFaceEEPath(face,edge_at(face,bottom),edge_at(face,top),vec(bottom),vec(top),[vec(h1),vec(h2)])
  elif step<5:
   a,b,probe=[(h1,(0,.30),(.1,.5)),(h2,(0,.70),(.1,.85)),(h1,(1,.40 if count==0 else .12),(.85,.3)),(h2,(1,.72 if count==0 else .88),(.85,.7))][step-1];face=face_at(*probe);hub=vertex_at(a);edge=edge_at(face,b);ok=native_ve(face,hub,edge,vec(b))
  else:
   nonlocal fan_plan
   if not fan_plan:
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));V=MapView(m);target=face_at(.39,.51)
    sectors=[]
    for face in sorted(V.point_ns[target],key=lambda z:z.num):
     hub=next(v for v in face.vertices if min(math.dist((v.p.x,v.p.y),h1),math.dist((v.p.x,v.p.y),h2))<1e-8)
     rays=[(e.head.p.x-hub.p.x,e.head.p.y-hub.p.y) if e.tail is hub else (e.tail.p.x-hub.p.x,e.tail.p.y-hub.p.y) for e in face.edges if e.tail is hub or e.head is hub]
     if len(rays)!=2:raise ValueError('two_hub_sector_has_no_two_rays')
     angle=math.atan2(rays[0][1],rays[0][0]);delta=(math.atan2(rays[1][1],rays[1][0])-angle+math.pi)%(2*math.pi)-math.pi;sectors.append((abs(delta),(hub.p.x,hub.p.y),angle,delta))
    sectors.sort(reverse=True);allocation=[1]*len(sectors)
    for _ in range(int(f)-len(sectors)):
     best=max(range(len(sectors)),key=lambda z:sectors[z][0]/(allocation[z]+1));allocation[best]+=1
    for (_,location,angle,delta),parts in zip(sectors,allocation):
     for j in range(1,parts):fan_plan.append((location,angle+delta*j/parts))
   location,angle=fan_plan[step-5];hub=vertex_at(location);dx,dy=math.cos(angle),math.sin(angle);face=face_at(hub.p.x+.06*dx,hub.p.y+.06*dy);hits=[]
   for edge in face.edges:
    if edge.tail is hub or edge.head is hub:continue
    ex,ey=edge.head.p.x-edge.tail.p.x,edge.head.p.y-edge.tail.p.y;den=ex*dy-ey*dx
    if abs(den)<1e-10:continue
    t=((hub.p.x-edge.tail.p.x)*dy-(hub.p.y-edge.tail.p.y)*dx)/den
    if 1e-7<t<1-1e-7:
     point=Graph.Vector(edge.tail.p.x+t*ex,edge.tail.p.y+t*ey);distance=(point.x-hub.p.x)*dx+(point.y-hub.p.y)*dy
     if distance>0:hits.append((distance,edge,point))
   if not hits:raise ValueError('planned_sector_ray_has_no_hit')
   _,edge,point=min(hits,key=lambda z:z[0]);ok=native_ve(face,hub,edge,point)
  if not ok:raise ValueError('native_two_hub_core_rejected_at_'+str(step))
  B.generation_trace.append(dict(split_type='EEPath' if step==0 else 'VE',sampling_policy='native two-hub source and point-neighbor fan',core_step=step));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):core=B.BuildRandomMap(core_n,1,1,seed)
 with transactions():
  if int(p)>2:core=refine(core,request,seed)
  return pad_existing(core,n,seed,tier,request)
