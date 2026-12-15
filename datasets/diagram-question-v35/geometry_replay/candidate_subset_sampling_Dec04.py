"""Distinct dispersed proposals; every original geometry/filter check still follows."""
import itertools,math

def choose(seq,n,limit,rng):
 if n is None or n!=int(n) or n<0:return []
 n=int(n);candidates=list(seq)
 if n>len(candidates):return []
 rng.shuffle(candidates);total=math.comb(len(candidates),n)
 if total<=limit:return list(itertools.combinations(candidates,n))
 result=[];seen=set()
 while len(result)<limit:
  indices=tuple(sorted(rng.sample(range(len(candidates)),n)))
  if indices in seen:continue
  seen.add(indices);result.append(tuple(candidates[i] for i in indices))
 return result
