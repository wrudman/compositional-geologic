"""Preserve contact construction, add genuine native path turns to the target."""
from unittest.mock import patch
import Split,Graph
from constructive_HK_contact_examples_Nov27 import build_contacts
from constructive_C098_interior_six_Dec03 import make_map as six_map

def make_map(seed,n=12,neighbors=4,vertices=12):
 original=Split.SplitFaceEEPath;calls=0
 def expand(face,ea,eb,pa,pb,path):
  nonlocal calls
  calls+=1
  if vertices==4 and calls in (1,2):path=[path[0],path[-1]]
  if vertices==12 and calls==1 and len(path)==4:
   lo,hi=path[0],path[-1];fractions=[0,.15,.3,.45,.6,.725,.875,1];offsets=[0,.08,.035,.09,-.025,-.06,.04,0]
   path=[Graph.Vector(lo.x+dx,lo.y+(hi.y-lo.y)*t) for dx,t in zip(offsets,fractions)]
  return original(face,ea,eb,pa,pb,path)
 with patch.object(Split,'SplitFaceEEPath',expand):return six_map(seed,n) if neighbors==6 else build_contacts(seed,omit_right_contacts=True) if neighbors==2 else build_contacts(seed)
