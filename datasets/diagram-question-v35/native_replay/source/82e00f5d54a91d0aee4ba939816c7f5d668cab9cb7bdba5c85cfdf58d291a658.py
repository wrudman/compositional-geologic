"""Controlled three-answer crossing cores with exact-task background padding."""
from constructive_C099_six_controlled_Dec04 import make_map as core
from existing_map_padding_v11_Dec13 import pad_existing
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-099' or request['property_level']!=6 or request['feature_level'] not in (4,7) or request.get('_target_category')!='3':raise ValueError('controlled six-crossing three-answer profile required')
 with transactions():m=core(seed,request['feature_level'],3)
 with transactions():return pad_existing(m,n,seed,tier,request)
