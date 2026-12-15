"""Area-ranking readability; local candidate-count bounds unchanged."""
MIN_AREA_RATIO=1.2
POLICY='Consecutive regions ranked by area must have area ratio at least 1.2. Prefer varied, moderately separated areas over repeatedly choosing extremely disparate sizes; this is an empirical readability rule, to be checked in the pilot.'
def assess(values):
 areas=sorted(values);ratios=[b/a for a,b in zip(areas,areas[1:])] if areas and areas[0]>0 else []
 return {'acceptable':len(areas)>=2 and areas[0]>0 and all(r>=MIN_AREA_RATIO-1e-9 for r in ratios),'adjacent_area_ratios':ratios,'largest_adjacent_area_ratio':max(ratios) if ratios else float('inf')}
