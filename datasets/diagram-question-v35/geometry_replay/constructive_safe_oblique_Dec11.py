"""Independently angled recursive proposals with isolated, validated retries."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split
from oblique_background_proposals_Dec11 import split_background
from trial_native_transactions_Dec11 import guarded,transactions

def make_map(seed,n,tier='complex',path_probability=None):
 rng=np.random.default_rng(seed)
 def add(structure_complexity='current'):
  for attempt in range(160):
   fs=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)[:4]
   f=fs[0] if attempt<12 else fs[int(rng.integers(len(fs)))];path=tier=='complex' and rng.random()<(path_probability if path_probability is not None else (.78 if n==20 else .72 if n==14 else .85))
   if guarded(split_background,f,path):
    B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'independent oblique native cuts; in-place transaction rollback'});return
  raise ValueError('safe_oblique_proposal_limit')
 with transactions(),patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
