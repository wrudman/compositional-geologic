"""Necessary-count bounds and small quota matchings for productive missing-cell searches."""
import math,collections,json
FIELDS=('condition_id','property_level','feature_level','region_count','global_tier')
def cell(x):return tuple(x[z] for z in FIELDS)
def group(k):return k[:3]+(k[4],)
def minimum_regions(r):
 c,p,f,n,t=cell(r);p=0 if p is None else p;f=0 if f is None else f
 if c in {'C-003','C-006'}:return int(f)+1
 if c=='C-008':return max(1,int(f)-1)
 if c in {'C-012','C-013','C-045','C-009','C-097','C-121'}:return int(p)+1
 if c in {'C-014','C-016','C-017','C-024','C-044','C-046','C-048','C-050','C-080'}:return int(p)
 if c in {'C-055','C-100','C-118'}:return int(p)+2
 if c in {'C-057','C-098','C-099','C-120'}:return max(int(p),int(f)+1)
 if c=='C-059':return int(p+f)
 if c=='C-060':return max(int(p),math.ceil(f)+1)
 if c=='C-079':return int(p)+1
 if c=='C-081':return int(p)//2+1
 if c in {'C-101','C-122'}:return int(p)+2
 if c=='C-102':return math.ceil((p+5)/2)
 if c=='C-123':return math.ceil(p/2)+2
 return 1

def maximum_matching(edges,capacities):
 assigned={};slots=[(cat,j) for cat,count in capacities.items() for j in range(count)]
 def augment(slot,seen):
  for k in edges.get(slot[0],set()):
   if k in seen:continue
   seen.add(k)
   if k not in assigned or augment(assigned[k],seen):assigned[k]=slot;return True
  return False
 for slot in sorted(slots,key=lambda z:len(edges.get(z[0],set()))):augment(slot,set())
 return len(assigned)

class GainPlanner:
 def __init__(self,plan,report,items):
  self.keys=collections.defaultdict(set);self.edges=collections.defaultdict(lambda:collections.defaultdict(set));self.cap={tuple(x['group']):x['answer_targets'] for x in report['distributions']};self.actual={tuple(x['group']):x['accepted'] for x in report['distributions']};self.upper={};self.cached={};self.invalid_rules=set()
  for x in items:
   if x['region_count']<minimum_regions(x):self.invalid_rules.add(x['condition_id'])
  for r in plan['requests']:
   k=cell(r)
   if not self.impossible(r):self.keys[group(k)].add(k)
  for x in items:
   k=cell(x)
   if k in self.keys[group(k)]:self.edges[group(k)][x['answer_quota_category']].add(k)
  for g,keys in self.keys.items():
   if not self.cap.get(g):self.cap[g]={None:len(keys)}
   self.upper[g]=maximum_matching(self.edges[g],self.cap[g])
 def impossible(self,r):return r['condition_id'] not in self.invalid_rules and r['region_count']<minimum_regions(r)
 def score(self,k,category,missing):
  token=k,category
  if token in self.cached:return self.cached[token]
  g=group(k);base=self.upper.get(g,0);edges={c:set(v) for c,v in self.edges[g].items()};edges.setdefault(category,set()).add(k)
  if maximum_matching(edges,self.cap[g])>base:score=3
  elif base>self.actual.get(g,0):score=2
  else:
   score=0
   # A missing full-quota alternative and an occupied short-quota alternative
   # can form a two-edge augmenting path. Both still need valid native examples.
   if k not in missing:
    for other in self.keys[g]&missing:
     for cat in self.cap[g]:
      if other in edges.get(cat,set()):continue
      edges.setdefault(cat,set()).add(other)
      improvement=maximum_matching(edges,self.cap[g])>base
      edges[cat].remove(other)
      if improvement:score=1;break
     if score:break
  self.cached[token]=score;return score
 def report(self,plan):
  proof=[dict(setting=list(cell(r)),minimum_regions=minimum_regions(r),reason='Necessary object-count or incident-angle bound; search skip only, frozen plan and quota denominators unchanged.') for r in plan['requests'] if self.impossible(r)]
  return dict(necessary_count_skips=proof,disabled_rules_due_to_existing_candidate_contradiction=sorted(self.invalid_rules),scope='Proposal prioritization only. No study bound, filter, quota, pairing rule or exact-cell capacity is changed.',group_matching_upper_bounds=[dict(group=list(g),pool_matching_upper_bound=n,selected=self.actual.get(g,0)) for g,n in self.upper.items()])
