"""Fixed-N native contact cores with optional pre-split path detail."""
import math,numpy as np
from unittest.mock import patch
import Split,Graph
from constructive_HK_contact_examples_Nov27 import build_contacts
from constructive_C099_seven_Dec04 import make_map as seven
from existing_map_padding_v3_Dec13 import pad_existing
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0,answer_mode="mixed"):
 cid,p,f=(request[k] for k in ['condition_id','property_level','feature_level']);original=Split.SplitFaceEEPath;calls=0;rng=np.random.default_rng(seed)
 def enrich(face,ea,eb,pa,pb,path):
  nonlocal calls
  calls+=1;path=list(path)
  if tier=='complex' and calls<=2:
   points=[pa]+path+[pb];expanded=[]
   for j,(a,b) in enumerate(zip(points,points[1:])):
    dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy)
    count=3+int((variant+j+calls)%3==0) if length>.23 else 0
    if answer_mode=="point_both" and calls==2 and j==2:count=0
    if count and length/(count+1)<.041:count=0
    offsets=([0,.035,0] if count==3 else [0,.035,-.035,0]) if count else []
    for k,offset in enumerate(offsets,1):expanded.append(Graph.Vector(a.x+dx*k/(count+1)-dy/length*offset,a.y+dy*k/(count+1)+dx/length*offset))
    if j<len(points)-2:expanded.append(b)
   path=expanded
  return original(face,ea,eb,pa,pb,path)
 omit=(cid=='C-099' and f==2) or (cid=='C-120' and p==4)
 orientation=(seed//13)%8;warp=(.025*((seed%3)-1),.02*(((seed//3)%3)-1))
 with transactions(),patch.object(Split,'SplitFaceEEPath',enrich):
  if cid=='C-099' and f==7:core=seven(seed,12)
  else:
   from constructive_contact_modes_v3_Dec13 import build_contacts_modes
   core=build_contacts_modes(seed,answer_mode=answer_mode,omit_right_contacts=omit,orientation=orientation,warp=warp)
 # Padding must not inherit core-only path enrichment.
 return pad_existing(core,n,seed,tier,request)
