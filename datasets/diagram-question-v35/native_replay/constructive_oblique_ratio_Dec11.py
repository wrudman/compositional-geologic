"""Native compact but irregular recursive partitions; no bend quota."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split
from oblique_background_proposals_Dec11 import split_background

def make_map(seed,n,tier='complex',bend_count=2):
 rng=np.random.default_rng(seed)
 def add(structure_complexity='current'):
  for attempt in range(240):
   fs=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)[:4]
   f=fs[0] if attempt<20 else fs[int(rng.integers(len(fs)))];path=tier=='complex' and rng.random()<[.50,.65,.80,.95][seed%4]
   if split_background(f,path=path):
    B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'bbox-balanced recursive irregular split'});return
  raise ValueError('bbox_balanced_proposal_limit')
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
