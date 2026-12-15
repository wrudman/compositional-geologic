"""Bounded native proposal retries; all original core, path and task checks retained."""
from constructive_midpoint_core_v106_Dec14 import make_map as proposal

def make_map(seed,n,tier,request,variant=0):
 errors=[]
 for attempt in range(6):
  try:
   result=proposal(seed+1009*attempt,n,tier,request,variant)
   result.generation_trace.append(dict(split_type='bounded_native_retry',root_seed=seed,successful_attempt=attempt,effective_seed=seed+1009*attempt));return result
  except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError) as e:errors.append(str(e))
 raise ValueError('midpoint_native_retry_exhausted:'+errors[-1])
