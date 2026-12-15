"""Guard intermediate geometry deterministically; retain all completed-map filters."""
from unittest.mock import patch
import importlib
from existing_map_padding_v42_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 name=request['_witness_base_module'];module=importlib.import_module(name)
 with patch.object(module,'pad_existing',pad_existing):return module.make_map(seed,n,tier,request,variant=variant)
