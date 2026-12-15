"""Preserve a native concave two-neighbor all-selected core during padding."""
from trial_native_transactions_Dec11 import transactions
from constructive_C057_two_all_Dec04 import make_map as core
from existing_map_padding_v139_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-057' or request['feature_level']!=2 or request.get('_target_category')!='"all"':raise ValueError('two-neighbor all-selected profile required')
 with transactions():m=core(seed,int(request['property_level']))
 with transactions():return pad_existing(m,n,seed,tier,request)
