"""Meaningful set combination across extended lines."""
POLICY='For multiple lines, prefer each line contributing at least one region not crossed by any other selected line, and at least one region crossed by multiple lines. Prefer at least one labeled region not crossed by any line. These are sampling preferences, not new bounds or hard geometry constraints.'
def assess(sequences,all_regions):
 sets=[set(s) for s in sequences];combined=set().union(*sets)
 unique=[sorted(s-set().union(*(t for j,t in enumerate(sets) if j!=i))) for i,s in enumerate(sets)]
 overlap=sorted(name for name in combined if sum(name in s for s in sets)>1)
 excluded=sorted(set(all_regions)-combined)
 return {'unique_regions_per_line':unique,'shared_crossed_regions':overlap,'uncrossed_regions':excluded,'line_contribution_preferred':len(sets)==1 or all(unique),'overlap_preferred':len(sets)==1 or bool(overlap),'selection_preferred':bool(excluded)}
