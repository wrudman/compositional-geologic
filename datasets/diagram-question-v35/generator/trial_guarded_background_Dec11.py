"""Varied oblique background proposals, retaining all native thresholds."""
import numpy as np
from trial_native_transactions_Dec11 import guarded
from contact_background_proposals_Dec11 import split_background as propose

def split_background(face,path=False):
 bends=int(np.random.choice([1,2,3,4],p=[.1,.4,.35,.15]))
 return guarded(lambda face,path=False:propose(face,path=path,bends=bends),face,path)
