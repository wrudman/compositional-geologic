"""Direction-comparison sampling without unnecessary angle-size constraints."""
POLICY='Prefer nonreflex angle candidates. For No answers with three or more angles, prefer the first direction mismatch at the last candidate, so participants need to inspect the full list. Preserve ±15-degree opening-direction tolerance, Yes/No balance and unique owner-first locators. No angle-size-gap rule is imposed.'
def assess(values,directions):
 mismatch=next((i for i in range(1,len(directions)) if directions[i]!=directions[0]),None)
 return {'opening_nonreflex':all(a<180 for a in values),'first_direction_mismatch':mismatch,'direction_scan_preferred':mismatch is None or mismatch==len(directions)-1}
