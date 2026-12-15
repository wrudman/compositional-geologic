"""Soft layout preferences shared by C009 and C097; no validity relaxation."""
import math
from collections import Counter
POLICY='Mix native straight EE/VE/VV maps, native path-split maps and directed contact maps. Prefer distributed contact points, balanced region areas and readable shapes; downweight single-junction fans and repeated contact templates. Retain some varied layouts; rotations alone are not a new topology. Audit achieved family/contact-layout diversity rather than assuming requested weights were met.'
def assess(V,target,neighbors):
 groups=Counter()
 for g in neighbors:
  shared=set(V.bound[target])&set(V.bound[g]);groups[tuple(sorted(v.num for v in shared))]+=1
 n=len(neighbors);largest=max(groups.values(),default=0);area=V.areas[target]/(V.m.bounds[0]*V.m.bounds[1]);preferred=(len(groups)>=min(n,max(2,math.ceil(n*.6))) and largest<=max(1,math.ceil(n*.4)) and .06<=area<=.5)
 return {'contact_group_count':len(groups),'contact_group_sizes':sorted(groups.values(),reverse=True),'largest_contact_group_fraction':largest/n if n else 0,'target_area_fraction':area,'point_neighbor_layout_preferred':preferred}
