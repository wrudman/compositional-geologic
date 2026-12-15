"""Native straight target edges with separately curved outer interfaces."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore
from existing_map_padding_v25_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 k=6;rng=np.random.default_rng(seed)
 if request['condition_id'] not in ('C-009','C-097','C-100'):raise ValueError('distributed point-ring question required')
 angles=np.arange(k)*2*math.pi/k+math.radians(float(rng.uniform(19,21)));radius=float(rng.uniform(.36,.38));points=[np.array([.5,.5])+radius*np.array([math.cos(t),math.sin(t)]) for t in angles];center=np.mean(points,axis=0)
 def distance(q,a,b):
  v=b-a;t=np.clip(np.dot(q-a,v)/np.dot(v,v),0,1);return float(np.linalg.norm(q-a-t*v))
 choices=[]
 for start in range(k):
  left=[(start+j)%k for j in range(k//2+1)];right=[(start+k//2+j)%k for j in range(k-k//2+1)];score=min(distance(points[v],points[a],points[b]) for v in right[1:-1] for a,b in zip(left,left[1:]));choices.append((score,left,right))
 _,left,right=max(choices,key=lambda x:x[0]);spokes=[]
 for index,q in enumerate(points):
  a=points[(index-1)%k]-q;b=points[(index+1)%k]-q;d=-(a/np.linalg.norm(a)+b/np.linalg.norm(b));d/=np.linalg.norm(d);steps=[(limit-q[axis])/d[axis] for axis in (0,1) for limit in (0,1) if abs(d[axis])>1e-10 and (limit-q[axis])/d[axis]>1e-8];end=q+min(steps)*d;end=np.clip(end,0,1);spokes.append(end)
 capacity=[max(0,min(6,int(np.linalg.norm(q-p)/.066)-1)) for p,q in zip(points,spokes)];allocation=[0]*k;goal=max(0,round(2.5*n)-k-2*max(0,n-(k+1))) if tier=='complex' else 0
 for _ in range(min(goal,sum(capacity))):
  eligible=[j for j in range(k) if allocation[j]<capacity[j]]
  if not eligible:break
  best=max(eligible,key=lambda j:np.linalg.norm(spokes[j]-points[j])/(allocation[j]+1));allocation[best]+=1
 def vector(p):return Graph.Vector(float(p[0]),float(p[1]))
 def nodes(a,b,count,phase=1):
  d=b-a;length=np.linalg.norm(d);normal=np.array([-d[1],d[0]])/length
  if count==1:fractions=[.5];offsets=[.085*length]
  elif count==2:fractions=[.4,.7];offsets=[.13*length,.13*length]
  elif count==3:fractions=[.3,.5,.7];offsets=[0,.066*length,0]
  else:
   fractions=list(np.linspace(1/(count+1),count/(count+1),count));amp=length/(count+1)*.33;offsets=[0]+[amp*(-1)**j for j in range(count-2)]+[0]
  return [vector(a+d*t+phase*normal*offset) for t,offset in zip(fractions,offsets)]
 step=0;intermediate=left[1:-1]+right[1:-1]
 def add(*args,**kwargs):
  nonlocal step
  if step==0:
   a,b=left[0],left[-1];pa,pb=spokes[a],spokes[b];face=face_at(.5,.5);ea,eb=edge_at(face,pa),edge_at(face,pb);path=nodes(pa,points[a],allocation[a])+[vector(points[j]) for j in left]+nodes(points[b],pb,allocation[b]);ok=Split.SplitFaceEEPath(face,ea,eb,vector(pa),vector(pb),path) if ea is not eb else Split.SplitFaceSameEdgePath(face,ea,vector(pa),vector(pb),path)
  elif step==1:
   face=face_at(*center);ok=Split.SplitFaceVVPath(face,vertex_at(points[right[0]]),vertex_at(points[right[-1]]),[vector(points[j]) for j in right[1:-1]])
  else:
   j=intermediate[step-2];p,q=points[j],spokes[j];d=(q-p)/np.linalg.norm(q-p);face=face_at(*(p+.025*d));hub=vertex_at(p);edge=edge_at(face,q);ok=False
   for count in range(allocation[j],-1,-1):
    for phase in (1,-1):
     saved=snapshot();ok=Split.SplitFaceVEPath(face,hub,edge,vector(q),nodes(p,q,count,phase)) if count else Split.SplitFaceVE(face,hub,edge,vector(q))
     if ok:break
     restore(saved)
    if ok:break
  if not ok:raise ValueError('native_ranked_ring_split_rejected_'+str(step))
  B.generation_trace.append(dict(split_type='EEPath' if step==0 else 'VVPath' if step==1 else 'VEPath',sampling_policy='regular center polygon with native distributed contact interfaces',ring_step=step));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(k+1,1,1,seed)
 with transactions():return pad_existing(m,n,seed,tier,request)
