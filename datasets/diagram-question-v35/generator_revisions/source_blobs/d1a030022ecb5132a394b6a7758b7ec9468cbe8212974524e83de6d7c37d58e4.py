"""Use larger early native background cuts without changing any task checks."""
from unittest.mock import patch
import importlib
from existing_map_padding_v25_Dec13 import pad_existing
BASES={'constructive_two_hub_v12_Dec13','constructive_answer_three_v20_Dec13','constructive_all_two_v19_Dec13','constructive_bridge_v13_Dec13','constructive_exit_caps_v18_Dec13','constructive_extension_v8_Dec13','constructive_neighbor_sets_v10_Dec13','constructive_ranked_boundary_v23_Dec13','constructive_controlled_detail_v24_Dec13'}
def make_map(seed,n,tier,request,variant=0):
 name=request['_base_recipe_module']
 if name not in BASES:raise ValueError('Unregistered base constructor')
 module=importlib.import_module(name)
 with patch.object(module,'pad_existing',pad_existing):return module.make_map(seed,n,tier,request,variant=variant)
