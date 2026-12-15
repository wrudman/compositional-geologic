"""Native convex six/ten-angle caps with one readable widest angle."""
import json,math,numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from protected_padding_v55_Dec14 import fixed_n

def core(seed,corners,category):
 rng=np.random.default_rng(seed);count=corners-2;special=1 if count==4 else 3;turns=[55.,17.6,30.,30.] if count==4 else [27.6]*count;turns[special]=17.6;dirs=np.zeros(count+1);dirs[special]=math.radians(8.8);dirs[special+1]=math.radians(-8.8)
 for i in range(special-1,-1,-1):dirs[i]=dirs[i+1]+math.radians(turns[i])
 for i in range(special+2,count+1):dirs[i]=dirs[i-1]-math.radians(turns[i-1])
 weights=np.ones(count+1);positive=np.sin(dirs)>0;weights[positive]=-np.sin(dirs[~positive]).sum()/np.sin(dirs[positive]).sum();width=float(rng.uniform(.55,.60));length=width/(weights*np.cos(dirs)).sum();start=(.5-width/2,0.);points=[np.array(start)]
 for theta,weight in zip(dirs,weights):points.append(points[-1]+length*weight*np.array([math.cos(theta),math.sin(theta)]))
 end=(.5+width/2,0.);rotation={'Down':0,'Right':1,'Up':2,'Left':3}[category]
 def tr(p):
  x,y=map(float,p)
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def add(*args,**kwargs):
  face=face_at(.5,.5);a,b=tr(start),tr(end);nodes=[Graph.Vector(*tr(p)) for p in points[1:-1]]
  if not Split.SplitFaceSameEdgePath(face,edge_at(face,a),Graph.Vector(*a),Graph.Vector(*b),nodes):raise ValueError('convex_cap_native_path_rejected')
  B.generation_trace.append(dict(split_type='SameEdgePath',sampling_policy='convex cap with unique widest turn and requested opening direction'))
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(2,1,1,seed)

def make_map(seed,n,tier,request,variant=0):return fixed_n(lambda:core(seed,int(request['property_level']),json.loads(request['_target_category'])),n,seed,tier,request)
