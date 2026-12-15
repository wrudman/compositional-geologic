"""Sampling preferences for centroid-origin area-comparison paths."""
POLICY='C-042: balance the largest region at the start, middle and end of the crossed-region sequence where feasible (two-region paths have no middle). Keep the 2–4 bounds; prefer 3–4 regions in unconstrained full sampling, retaining two-region lower examples. Counts include the starting region. Preserve readable centroids, 5% crossing-area clarity and largest/runner-up area ratio >=1.2, preferably >=1.4.'
LEVEL_WEIGHTS={2:1,3:2,4:2}
def category(sequence,answer):
 index=sequence.index(answer)
 return 'start' if index==0 else 'last' if index==len(sequence)-1 else 'middle'
def assess(sequence,answer):
 return {'answer_path_position':sequence.index(answer),'answer_path_category':category(sequence,answer),'crossed_distinct_region_count':len(set(sequence)),'path_length_preferred':len(set(sequence))>=3}
