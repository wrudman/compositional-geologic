"""Isolate queried geometry from native background-structure proposals."""
from unittest.mock import patch
import json
from reserved_native_context_v27_Dec13 import build
from existing_map_padding_v28_Dec13 import pad_existing
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 cid,p,f=[request[z] for z in ['condition_id','property_level','feature_level']];height=.62 if variant%2 else .55;r=dict(request,_reserved_background_y=height)
 if cid=='C-120':
  if r.get('_target_category')!='"none"':raise ValueError('reserved exit cap requires None')
  import constructive_exit_caps_v18_Dec13 as base
  from reserved_exit_core_v27_Dec13 import make_core
  def reserved_core(s,category):return build(lambda:make_core(s,category,height),s,height)
  with patch.object(base,'make_core',reserved_core),patch.object(base,'pad_existing',pad_existing):return base.make_map(seed,n,tier,r,variant)
 if cid=='C-057':
  from reserved_all_core_v27_Dec13 import make_map as core
  if f!=2 or r.get('_target_category')!='"all"':raise ValueError('reserved all core requires two neighbors')
  m=build(lambda:core(seed,p,height),seed,height)
 elif cid=='C-099':
  from reserved_count_core_v27_Dec13 import make_map as core
  if p!=6 or f not in (4,7):raise ValueError('reserved controlled count requires six crossings')
  m=build(lambda:core(seed,f,json.loads(r['_target_category']),height),seed,height)
 else:raise ValueError('unsupported reserved-core type')
 with transactions():return pad_existing(m,n,seed,tier,r)
