"""Distributed vertex-only neighbors at distinct regular-polygon vertices."""
from unittest.mock import patch
import math,itertools,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces
import constructive_point_ring_core_v33_Dec13 as ring
from constructive_HK_contact_examples_Nov27 import face_at,vertex_at,edge_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore
from existing_map_padding_v25_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 count=int(request['property_level']);rng=np.random.default_rng(seed)
 if count not in (2,4,6):raise ValueError('point-ring workload must be 2, 4 or 6')
 with patch.object(ring,'pad_existing',lambda m,*a,**k:m):m=ring.make_map(seed,n,tier,request,variant)
 with transactions():
  target=face_at(.5,.5);points=list(dict.fromkeys(target.trueVertices));center=np.array([.5,.5]);choices=list(itertools.combinations(points,count))
  def score(vs):
   ys=sorted(v.p.y for v in vs);return min(b-a for a,b in zip(ys,ys[1:]))
  selected=max(choices,key=score);direction=1 if seed%2 else -1;tasks=[]
  for vertex in selected:
   p=np.array([vertex.p.x,vertex.p.y]);d=p-center;d/=np.linalg.norm(d);angle=direction*math.pi/3;dx,dy=d;d=np.array([dx*math.cos(angle)-dy*math.sin(angle),dx*math.sin(angle)+dy*math.cos(angle)]);distances=[(limit-p[axis])/d[axis] for axis in (0,1) for limit in (0,1) if abs(d[axis])>1e-10 and (limit-p[axis])/d[axis]>1e-8];q=np.clip(p+min(distances)*d,0,1);tasks.append((float(np.linalg.norm(q-p)),p,q))
  tasks.sort(key=lambda z:z[0])
  for index,(length,p,q) in enumerate(tasks):
   vertex=vertex_at(p);d=(q-p)/length;face=face_at(*(p+.025*d));edge=edge_at(face,q);current=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices);goal=round(2.5*n)-2*max(0,n-(7+count));remaining=count-index;wanted=max(0,min(5,round((goal-current)/remaining))) if tier=='complex' else 0;ok=False
   for bends in range(wanted,-1,-1):
    if bends and length/(bends+1)<.06:continue
    for phase in (1,-1):
     saved=snapshot();nodes=ring_nodes(p,q,bends,phase)
     try:ok=Split.SplitFaceVEPath(face,vertex,edge,Graph.Vector(*q),nodes) if bends else Split.SplitFaceVE(face,vertex,edge,Graph.Vector(*q))
     except (ValueError,AssertionError,IndexError):ok=False
     if ok:break
     restore(saved)
    if ok:break
   if not ok:raise ValueError('native_distributed_point_sector_rejected')
   B.generation_trace.append(dict(split_type='VEPath' if bends else 'VE',sampling_policy='add a vertex-only neighbor at a distinct target vertex',contact_vertex_id=vertex.num))
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace)
  return pad_existing(m,n,seed,tier,request)

def ring_nodes(a,b,count,phase):
 d=b-a;length=np.linalg.norm(d);normal=np.array([-d[1],d[0]])/length
 if count==1:fractions=[.5];offsets=[.085*length]
 elif count==2:fractions=[.4,.7];offsets=[.13*length,.13*length]
 elif count==3:fractions=[.3,.5,.7];offsets=[0,.066*length,0]
 else:
  fractions=list(np.linspace(1/(count+1),count/(count+1),count));amp=length/(count+1)*.33;offsets=[0]+[amp*(-1)**j for j in range(count-2)]+[0]
 return [Graph.Vector(*(a+d*t+phase*normal*offset)) for t,offset in zip(fractions,offsets)]
