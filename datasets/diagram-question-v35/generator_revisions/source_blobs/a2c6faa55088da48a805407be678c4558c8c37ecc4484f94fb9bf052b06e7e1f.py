"""Readability policy for actual area comparisons, not area centroids or cuts."""
IDS={'C-042','C-043','C-044','C-045','C-046'}
POLICY='Area comparisons: hard ratio minimum 1.2. Prefer ratios at least 1.4. For full rankings check every adjacent sorted pair; for largest-only questions check only largest/runner-up. Other geometric filters and workload bounds remain unchanged.'
def assess(cid,ev):
 values=ev['piece_areas'] if cid=='C-043' else list(ev['values' if cid in {'C-044','C-046'} else 'areas'].values())
 ranked=sorted(values)
 ratios=[b/a for a,b in zip(ranked,ranked[1:])] if len(ranked)>=2 and ranked[0]>0 else []
 if cid not in {'C-044','C-045'}:ratios=ratios[-1:]
 maximum=2.5 if cid in {'C-044','C-045'} else 2.0
 return {'area_comparison_acceptable':bool(ratios) and all(r>=1.2-1e-9 for r in ratios),'area_comparison_ratios':ratios,'area_comparison_preferred':bool(ratios) and all(1.4-1e-9<=r<=maximum for r in ratios)}
