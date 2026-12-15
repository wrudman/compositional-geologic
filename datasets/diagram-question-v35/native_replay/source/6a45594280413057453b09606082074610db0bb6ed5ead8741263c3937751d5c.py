"""Two-neighbor and controlled-crossing native extension proposals."""
from unittest.mock import patch
import math,json
import Split,BuildRandomMap as B,Graph
from constructive_two_neighbor_v5_Dec13 import make_core
from constructive_C057_two_all_Dec04 import make_map as all_core
from constructive_HK_contact_examples_Nov27 import build_contacts
from native_crossing_refinement_v5_Dec13 import refine
from existing_map_padding_v3_Dec13 import pad_existing
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 cid,p,f=[request[z] for z in ['condition_id','property_level','feature_level']];desired=json.loads(request['_target_category']) if request.get('_target_category') is not None else ('none','partial','all')[variant%3]
 original_same=Split.SplitFaceSameEdgePath;original_vv=Split.SplitFaceVVPath;original_ee=Split.SplitFaceEEPath;calls=0
 def detail(pa,pb,path,positive=False,clearance=.061):
  if tier!='complex':return list(path)
  points=[pa]+list(path)+[pb];expanded=[]
  for j,(a,b) in enumerate(zip(points,points[1:])):
   dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);count=(3+(variant+j)%2) if length>.23 else 0
   if length>.48:count=5
   if count and length/(count+1)<clearance:count=max(0,int(length/clearance)-1)
   if count<3:count=0
   offsets=([0]+[.035*(1 if positive else (-1)**k) for k in range(count-2)]+[0]) if count else []
   for k,off in enumerate(offsets,1):expanded.append(Graph.Vector(a.x+dx*k/(count+1)-dy/length*off,a.y+dy*k/(count+1)+dx/length*off))
   if j<len(points)-2:expanded.append(b)
  return expanded
 def same(face,edge,pa,pb,path):return original_same(face,edge,pa,pb,detail(pa,pb,path,True) if variant%3==0 else list(path))
 def vv(face,va,vb,path):return original_vv(face,va,vb,detail(va.p,vb.p,path,positive=(cid=='C-120' and desired!='all'),clearance=.071))
 def ee(face,ea,eb,pa,pb,path):return original_ee(face,ea,eb,pa,pb,detail(pa,pb,path))
 with transactions(),patch.object(Split,'SplitFaceSameEdgePath',same),patch.object(Split,'SplitFaceVVPath',vv),patch.object(Split,'SplitFaceEEPath',ee):
  if cid=='C-120':core=all_core(seed,int(p)) if desired=='all' else make_core(seed,str(desired))
  else:core=build_contacts(seed,omit_right_contacts=True,orientation=(seed//13)%8,warp=(.02*((seed%3)-1),.02*(((seed//3)%3)-1)))
 # Do not enrich the later padding/refinement splits implicitly.
 with transactions():
  core=refine(core,request,seed)
  B.generation_trace=list(core.generation_trace)
  return pad_existing(core,n,seed,tier,request)
