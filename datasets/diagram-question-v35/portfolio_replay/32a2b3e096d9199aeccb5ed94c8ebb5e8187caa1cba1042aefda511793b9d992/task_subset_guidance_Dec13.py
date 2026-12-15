"""Enumerate feasible comparison subsets before applying all existing task checks."""
import itertools,random
from unittest.mock import patch
import candidate_subset_sampling_Dec04 as sampling

def groups(V,k,mean):
 faces=list(V.fs);counts={f:len(V.all_ns[f]) for f in faces}
 for group in itertools.combinations(faces,int(k)):
  vals=[counts[f] for f in group]
  if sum(vals)==k*mean and vals.count(max(vals))==1:yield group

def stream(original,V,specs,need):
 if set(need)!={'C-060'}:yield from original(V,specs,need);return
 requests=need['C-060'];cache={};fallback=sampling.choose
 def guided(seq,n,limit,rng):
  if set(seq)==set(V.fs):
   if n not in cache:
    pool=[]
    for p,f in requests:
     if p==n:pool.extend(groups(V,p,f))
    rng.shuffle(pool);cache[n]=pool
   if cache[n]:return cache[n][:limit]
  return fallback(seq,n,limit,rng)
 with patch.object(sampling,'choose',guided):yield from original(V,specs,need)
