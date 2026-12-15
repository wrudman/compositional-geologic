"""Orientation quotas for extension tasks; do not rotate finished diagrams."""
import math
EXTENSION_TYPES={'C-036','C-043','C-050','C-057','C-092','C-099','C-106','C-113','C-120'}
BIN_COUNT=6
def source_edges(inputs):
 if 'source_edge' in inputs:return [inputs['source_edge']]
 for name in ['edges','cut_edges','extension_edges']:
  if name in inputs:return inputs[name]
 return []
def orientation_degrees(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))%180
def direction_bin(a,b):return min(5,int(orientation_degrees(a,b)//30))
def matches_targets(cid,level,feature,inputs,points,targets):
 target=targets.get((cid,level,feature))
 if target is None:return True
 edges=source_edges(inputs)
 if not edges:return True
 bins=[direction_bin(points[a],points[b]) for a,b in edges]
 return bins[0] in target if isinstance(target,(list,set,tuple)) else bins[0]==target

class DirectionQuotaSampler:
 """Pick an underrepresented direction before geometry filtering, then record success.

 Keep one instance for a full batch. A failed search does not increment counts;
 callers must report unmet bins rather than relax geometric filters.
 """
 def __init__(self):self.counts={}
 def target(self,condition_key,rng,allowed_bins=range(BIN_COUNT)):
  bins=list(allowed_bins);counts=self.counts.setdefault(condition_key,[0]*BIN_COUNT)
  minimum=min(counts[b] for b in bins)
  return rng.choice([b for b in bins if counts[b]==minimum])
 def record(self,condition_key,angle_bin):
  self.counts.setdefault(condition_key,[0]*BIN_COUNT)[angle_bin]+=1
