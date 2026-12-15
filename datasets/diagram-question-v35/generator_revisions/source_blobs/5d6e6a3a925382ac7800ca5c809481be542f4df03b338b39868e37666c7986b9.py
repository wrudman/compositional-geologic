"""Native two-target fans with explicitly overlapping, unequal nonempty point-neighbor sets."""
import math,numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions,snapshot,restore
from existing_map_padding_v45_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-102' or request.get('_target_category')!='"No"':raise ValueError('equal_sets_requires_C102_No')
 p=int(request['property_level']);count=p//2-2
 if count not in (2,4,6):raise ValueError('unsupported_equal_set_size')
 rng=np.random.default_rng(seed);L=.32+float(rng.uniform(-.02,.02));R=.68+float(rng.uniform(-.02,.02));y=.5+float(rng.uniform(-.02,.02));step=0
 tasks=[('EE',(L,0),(L,1),(.5,.5)),('EE',(R,0),(R,1),(.9,.5)),('EE',(L,y),(R,y),(.5,.75))]
 allocation=[count//2,count-count//2]
 for side,(x,k) in enumerate(zip((L,R),allocation)):
  ys=np.linspace(.16,.84,k+1)
  for value in ys:tasks.append(('VE',(x,y),(side,float(value)),(.1 if side==0 else .9,y)))
 if len(tasks)+1>n:raise ValueError('equal_set_core_exceeds_N')
 def v(z):return Graph.Vector(*z)
 def add(*args,**kwargs):
  nonlocal step
  kind,a,b,probe=tasks[step];face=face_at(*probe) if kind=='EE' else face_at(a[0]+.03*(b[0]-a[0]),a[1]+.03*(b[1]-a[1]));ok=False
  if kind=='EE':ok=Split.SplitFaceEE(face,edge_at(face,a),v(a),edge_at(face,b),v(b))
  else:
   start=vertex_at(a);edge=edge_at(face,b);length=math.dist(a,b);iv=sum(1e-8<z.p.x<1-1e-8 and 1e-8<z.p.y<1-1e-8 for z in Split.vertices);left=n-len([z for z in Split.faces if z.bounded]);wanted=min(3,max(0,round((2.5*n-iv)/max(1,left)))) if tier=='complex' else 0
   for bends in range(min(wanted,max(0,int(length/.07)-1)),-1,-1):
    saved=snapshot();dx,dy=b[0]-a[0],b[1]-a[1];amp=length/(bends+1)*.2 if bends else 0;nodes=[Graph.Vector(a[0]+dx*t-dy/length*amp*(-1)**j,a[1]+dy*t+dx/length*amp*(-1)**j) for j,t in enumerate(np.linspace(1/(bends+1),bends/(bends+1),bends))]
    try:ok=Split.SplitFaceVEPath(face,start,edge,v(b),nodes) if bends else Split.SplitFaceVE(face,start,edge,v(b))
    except (ValueError,AssertionError,IndexError):ok=False
    if ok:break
    restore(saved)
  if not ok:raise ValueError('native_equal_sets_split_rejected_'+str(step))
  B.generation_trace.append(dict(split_type=kind,sampling_policy='two-target shared point-neighbor fans',core_step=step));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):core=B.BuildRandomMap(len(tasks)+1,1,1,seed)
 with transactions():return pad_existing(core,n,seed,tier,request)
