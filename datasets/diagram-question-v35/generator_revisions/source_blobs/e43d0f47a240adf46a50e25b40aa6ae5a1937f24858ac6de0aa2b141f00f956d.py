"""Prefer a balanced mix of neighbor/line intersections without changing local bounds.

A full batch keeps one IntersectionQuotaSampler. Select a category before
searching geometry; call record_selected only after accepting the final item.
Failed searches leave quotas unchanged. Report unfilled categories rather than
relax geometry, workload bounds, or answer definitions.
"""
IDS={'C-057','C-099','C-120'}
CATEGORIES=('all','partial','none')
PREFERENCE_TEXT='For formal C-057 and C-120 batches, balance all neighbors selected, some selected, and None within each local × global setting where feasible. C-099 instead balances answer counts 0–3, capped by candidate and crossed-region counts. Report unmet quotas; do not relax bounds or geometric filters.'

def classify(candidates,selected):
 candidates=set(candidates);selected=set(selected)
 if not selected<=candidates:raise ValueError('Selected regions must be candidates')
 if not candidates:return 'none'
 return 'none' if not selected else ('all' if selected==candidates else 'partial')

def feasible_categories(crossed_count=None,neighbor_count=None):
 # An intersection cannot contain more elements than either input set.
 # Other geometric feasibility remains subject to native generation/search.
 return tuple(c for c in CATEGORIES if (c!='all' or (neighbor_count!=0 and (crossed_count is None or neighbor_count is None or crossed_count>=neighbor_count))) and (c!='partial' or (neighbor_count is None or neighbor_count>=2)))

class IntersectionQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng,crossed_count=None,neighbor_count=None):
  allowed=feasible_categories(crossed_count,neighbor_count)
  counts=self.counts.setdefault(key,dict.fromkeys(CATEGORIES,0));minimum=min(counts[c] for c in allowed)
  return rng.choice([c for c in allowed if counts[c]==minimum])
 def record_selected(self,key,item):
  ev=item['evidence'];category=classify(ev['candidate_neighbors'],set(ev['candidate_neighbors'])&set(ev['crossed_regions']))
  self.counts.setdefault(key,dict.fromkeys(CATEGORIES,0))[category]+=1
  return category

C099_COUNT_POLICY='For C-099, balance answer counts 0–3 within each local × global setting, capped by both candidate neighbors and interior-crossed regions. Keep the existing complexity definition and all geometry filters. Record only accepted examples; report unmet counts instead of relaxing constraints.'

def c099_feasible_counts(neighbor_count):
 if neighbor_count is None or neighbor_count<0:raise ValueError('C099 requires a nonnegative candidate count')
 return tuple(range(min(3,neighbor_count)+1))

class C099AnswerCountSampler:
 """Persistent quotas for actual answer cardinalities, rather than all/some/none."""
 def __init__(self):self.counts={}
 def target(self,key,rng,neighbor_count):
  allowed=c099_feasible_counts(neighbor_count)
  counts=self.counts.setdefault(key,{n:0 for n in allowed})
  if set(counts)!=set(allowed):raise ValueError('Candidate count changed within quota setting')
  minimum=min(counts.values())
  return rng.choice([n for n in allowed if counts[n]==minimum])
 def record_selected(self,key,item):
  ev=item['evidence'];candidates=set(ev['candidate_neighbors']);n=len(candidates&set(ev['crossed_regions']))
  allowed=c099_feasible_counts(min(len(candidates),item['property_level']))
  if n not in allowed:raise ValueError('Answer count outside C099 sampling range')
  counts=self.counts.setdefault(key,{k:0 for k in allowed});counts[n]+=1
  return n
 def report(self):
  return [{'setting':list(key),'accepted':dict(counts),'missing_counts':[n for n,c in counts.items() if c==0]} for key,counts in self.counts.items()]
