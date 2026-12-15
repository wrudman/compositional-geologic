"""C097: retain ratio >=1.2; prefer closer comparisons and balance reference location."""
PREFERENCE_TEXT='Prefer smaller second-nearest/nearest distance ratios among eligible C-097 references, retaining ratio >=1.2 and positive distances. No hard upper ratio. Balance frame/interior reference vertices within each local × global setting where feasible; audit achieved quotas.'
class ReferenceLocationQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng):
  counts=self.counts.setdefault(key,{'frame':0,'interior':0});least=min(counts.values())
  return rng.choice([kind for kind,n in counts.items() if n==least])
 def record_selected(self,key,item):
  kind=item['evidence']['reference_location'];counts=self.counts.setdefault(key,{'frame':0,'interior':0});counts[kind]+=1
