"""Dispatch only independently tested live-target constructor profiles."""
from constructive_two_hub_v12_Dec13 import make_map as points
from constructive_bridge_v13_Dec13 import make_map as bridge
def make_map(seed,n,tier,request,variant=0):
 return (bridge if request['condition_id']=='C-057' else points)(seed,n,tier,request,variant=variant)
