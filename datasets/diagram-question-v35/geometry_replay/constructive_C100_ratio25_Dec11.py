"""Protected point-contact cores with varied, transaction-safe background splits."""
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
import math
from constructive_HK_contact_examples_Nov27 import build_contacts
from constructive_C100_six_Dec04 import make_map as six
from trial_native_transactions_Dec11 import guarded,transactions
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n,neighbors):
 original=B.BuildRandomMap;native_path=Split.SplitFaceEEPath;native_vv=Split.SplitFaceVVPath;calls=0;bends=1+(seed//7)%6
 def proposal(face,path=False):return split_background(face,path=path,bends=bends)
 def background(face,*args):return guarded(proposal,face,True)
 def enrich(face,ea,eb,pa,pb,path):
  nonlocal calls
  calls+=1
  if n==8 and neighbors==2 and calls in (1,2):
   def inserted(a,b,count,startsign):
    dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);amp=.032+.002*(seed%4)
    return [Graph.Vector(a.x+dx*(i+1)/(count+1)-dy/length*amp*startsign*(-1)**i,a.y+dy*(i+1)/(count+1)+dx/length*amp*startsign*(-1)**i) for i in range(count)]
   path=inserted(pa,path[0],4 if calls==1 else 2,1)+path+inserted(path[-1],pb,2 if calls==1 else 3,1 if calls==1 else -1)
  return native_path(face,ea,eb,pa,pb,path)

 def cap(face,va,vb,path):
  if n==8 and neighbors==2 and len(path)==1:
   a,b=va.p,vb.p;dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy)
   path=[Graph.Vector((a.x+b.x)/2-dy/length*.065,(a.y+b.y)/2+dx/length*.065)]
  return native_vv(face,va,vb,path)
 with transactions(),patch.object(Split,'SplitFaceVVPath',cap),patch.object(Split,'SplitFaceEEPath',enrich),patch.object(B,'RandomlySplitEEPath',background),patch.object(B,'RandomlySplitEE',background):
  if neighbors==6:return six(seed,n,'complex',6)
  with patch.object(B,'BuildRandomMap',lambda ignored,x,y,s,*args,**kwargs:original(n,x,y,s,*args,**kwargs)):
   return build_contacts(seed,omit_right_contacts=neighbors==2,orientation=2*((seed//13)%2),warp=(.04*((seed%3)-1),.035*(((seed//3)%3)-1)))
