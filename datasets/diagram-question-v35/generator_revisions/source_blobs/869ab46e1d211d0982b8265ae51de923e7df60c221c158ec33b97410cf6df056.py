"""Native boundary-bridge cores for retained empty-intersection conditions."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions
from existing_map_padding_v11_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 cid,p,f=[request[z] for z in ['condition_id','property_level','feature_level']];rng=np.random.default_rng(seed);y=.50+float(rng.uniform(-.015,.015));L=.25;R=.75;a=.40+float(rng.uniform(-.012,.012));b=.60+float(rng.uniform(-.012,.012));bottom=y-.27
 if cid=='C-057' and f==2 or cid=='C-120' and f==2:
  tasks=[('EE',(L,0),(L,1),(.5,.5)),('EE',(R,0),(R,1),(.9,.5)),('EE',(L,y),(R,y),(.5,.8)),('notch',(a,y),(b,y),(.5,.2))]
 else:
  tasks=[('EE',(L,0),(L,1),(.5,.5)),('EE',(R,0),(R,1),(.9,.5)),('EE',(L,y),(R,y),(.5,.8)),('EE',(a,0),(a,y),(.5,.2)),('EE',(b,0),(b,y),(.7,.2)),('EE',(a,bottom),(b,bottom),(.5,.1))]
 if cid=='C-120' and f==6:
  tasks.extend([('EE',(L,y-.12),(a,y-.12),(.3,y-.08)),('EE',(b,y-.12),(R,y-.12),(.7,y-.08))])
 if cid=='C-057' and f==7:
  tasks.extend([('VE',(a,y),(a,1),(.3,.8)),('VE',(b,y),(b,1),(.7,.8)),('VE',(a,bottom),(.55,0),(.5,.1))])
 left=int(p)//2;right=int(p)-left
 for j in range(1,left):
  x=L*j/left;tasks.append(('EE',(x,0),(x,1),(x*.5,.5)))
 for j in range(1,right):
  x=R+(1-R)*j/right;tasks.append(('EE',(x,0),(x,1),((x+1)*.5,.5)))
 step=0
 def v(z):return Graph.Vector(*z)
 def add(*args,**kwargs):
  nonlocal step
  kind,pa,pb,probe=tasks[step];face=face_at(*probe)
  if kind=='notch':ok=Split.SplitFaceSameEdgePath(face,edge_at(face,pa),v(pa),v(pb),[v((a,bottom)),v((b,bottom))])
  elif kind=='VE':ok=Split.SplitFaceVE(face,vertex_at(pa),edge_at(face,pb),v(pb))
  else:ok=Split.SplitFaceEE(face,edge_at(face,pa),v(pa),edge_at(face,pb),v(pb))
  if not ok:raise ValueError('native_bridge_split_rejected_'+str(step))
  B.generation_trace.append(dict(split_type=kind,sampling_policy='native empty-intersection bridge with controlled boundary neighbors',core_step=step));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):core=B.BuildRandomMap(len(tasks)+1,1,1,seed)
 with transactions():return pad_existing(core,n,seed,tier,request)
