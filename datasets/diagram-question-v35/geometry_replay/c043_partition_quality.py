"""Final-piece visibility and soft area-contrast sampling for C043."""
MIN_PIECE_FRACTION=.05
MIN_LARGEST_RUNNER_UP_RATIO=1.2
POLICY='Every final piece must contain at least 5% of the original target region area. The largest/runner-up area ratio must be at least 1.2. Prefer ratios around 1.4–2.0 and sample both closer and moderate contrasts; very large contrasts and near-ties receive lower priority. These area-gap preferences do not change the local piece-count bounds.'
def assess(areas):
 total=sum(areas);ranked=sorted(areas,reverse=True)
 ratio=ranked[0]/ranked[1] if len(ranked)>1 and ranked[1]>0 else float('inf')
 fractions=[a/total for a in areas] if total>0 else []
 return {'acceptable':len(areas)>=2 and total>0 and min(fractions)>=MIN_PIECE_FRACTION-1e-9 and ratio>=MIN_LARGEST_RUNNER_UP_RATIO-1e-9,'piece_fractions':fractions,'largest_runner_up_ratio':ratio,'gap_band':'closer' if MIN_LARGEST_RUNNER_UP_RATIO<=ratio<1.5 else 'moderate' if 1.5<=ratio<=2.0 else 'outside_preferred_range'}
def extension_text(count):
 names=lambda p:', '.join(f'{p}{i+1}' for i in range(count-1))+' and '+f'{p}{count}' if count>1 else p+'1'
 return f'Extend e1 in both directions to form line L1.' if count==1 else f'Extend {names("e")} in both directions to form lines {names("L")}, respectively.'
class GapQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng):
  counts=self.counts.setdefault(key,{'closer':0,'moderate':0});n=min(counts.values());return rng.choice([b for b in counts if counts[b]==n])
 def record_selected(self,key,item):
  quality=assess(item['evidence']['piece_areas'])
  if not quality['acceptable']:raise ValueError('Partition fails hard area constraints')
  band=quality['gap_band']
  if band not in ('closer','moderate'):raise ValueError('Outside preferred area-gap bands')
  self.counts.setdefault(key,{'closer':0,'moderate':0})[band]+=1
