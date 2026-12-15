"""Exploratory native proposals; all final task/global checks remain upstream."""
import math
from unittest.mock import patch
import Split,Graph
from targeted_native_Dec13 import constructor as previous
from protected_padding_Dec13 import fixed_n

def constructor(seed,n,tier,r,i,fallback):
 cid,p,f=r['condition_id'],r['property_level'],r['feature_level'];variant=(i//5)%12
 if cid=='C-060' and f==2:
  from constructive_degree_chain_Dec13 import make_map
  core=min(n,8 if p<=4 else 10)
  return fixed_n(lambda:make_map(seed,core,'simple'),n,seed,tier,r),'task_preserving_branched_chain'
 if cid=='C-057':
  if variant%3==0 or f!=2:
   from constructive_C057_none_Dec04 import make_map
   builder=lambda:make_map(seed,int(p),-2 if f==2 else 0 if f==4 else 3)
  else:
   from constructive_C057_two_all_Dec04 import make_map
   builder=lambda:make_map(seed,int(p))
 elif cid=='C-099' and p==6 and f in (4,7):
  from constructive_C099_six_controlled_Dec04 import make_map
  builder=lambda:make_map(seed,int(f),variant%4)
 elif cid=='C-120' and p==6 and f in (4,6):
  if variant%3==0:
   from constructive_C120_six_all_Dec04 import make_map
   builder=lambda:make_map(seed,int(f))
  else:
   from constructive_C120_six_none_partial_Dec04 import make_map
   builder=lambda:make_map(seed,int(f),1 if variant%3==1 else 2)
 else:return previous(seed,n,tier,r,i,fallback)
 # Preserve all original path vertices and straight middle source segments.
 original=Split.SplitFaceEEPath
 def enrich(face,ea,eb,pa,pb,path):
  path=list(path)
  if tier=='complex' and path:
   def leg(a,b):
    dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);count=min(4,int(length/.09)-1)
    if count<1:return []
    amplitude=.025+.003*(seed%4)
    return [Graph.Vector(a.x+dx*j/(count+1)-dy/length*amplitude*(-1)**j,a.y+dy*j/(count+1)+dx/length*amplitude*(-1)**j) for j in range(1,count+1)]
   path=leg(pa,path[0])+path+leg(path[-1],pb)
  return original(face,ea,eb,pa,pb,path)
 with patch.object(Split,'SplitFaceEEPath',enrich):return fixed_n(builder,n,seed,tier,r),'protected_core_v2'
