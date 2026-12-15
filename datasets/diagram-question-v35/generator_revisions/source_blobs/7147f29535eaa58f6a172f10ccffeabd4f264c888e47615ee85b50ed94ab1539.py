"""Place native bends early in source-side boundaries, preserving all later anchors."""
from unittest.mock import patch
import Split,Graph,BuildRandomMap as B
from constructive_C099_six_controlled_Dec04 import make_map as core
from trial_native_transactions_Dec11 import transactions,snapshot,restore
from existing_map_padding_v22_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-099' or request['property_level']!=6 or request['feature_level'] not in (4,7) or request.get('_target_category')!='3':raise ValueError('controlled-detail profile requires six crossings and three answers')
 original=Split.SplitFaceEE;enriched=0
 def split(face,ea,pa,eb,pb):
  nonlocal enriched
  if tier=='complex' and enriched<2 and abs(pa.x-pb.x)<1e-8 and {round(pa.y,8),round(pb.y,8)}=={0,1} and (abs(pa.x-.15)<1e-8 or abs(pa.x-.85)<1e-8):
   enriched+=1;x=pa.x;ys=[.14,.24,.34,.44,.54];amp=.034 if variant%2 else .036;offsets=[0,amp,-amp,amp,0];nodes=[Graph.Vector(x+off,y) for off,y in zip(offsets,ys)]
   if pa.y>pb.y:nodes.reverse()
   saved=snapshot()
   if Split.SplitFaceEEPath(face,ea,eb,pa,pb,nodes):
    B.generation_trace.append(dict(split_type='EEPath',sampling_policy='early native boundary detail between preserved source anchors',added_bends=len(nodes)));return True
   restore(saved)
  return original(face,ea,pa,eb,pb)
 with transactions(),patch.object(Split,'SplitFaceEE',split):m=core(seed,request['feature_level'],3)
 with transactions():return pad_existing(m,n,seed,tier,request)
