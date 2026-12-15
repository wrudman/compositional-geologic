"""Angle-size comparison gaps, distinct from boundary turning thresholds."""
POLICY='Every angle actually checked against a1 must differ by at least 5 degrees; prefer at least 10 degrees. Stop at the first larger angle; for None check all remaining angles. Target about 10% None where feasible; keep workload bounds unchanged.'
def assess(values):
 first=next((i for i in range(1,len(values)) if values[i]>values[0]+1e-7),None)
 checked=values[1:first+1] if first is not None else values[1:]
 gaps=[abs(v-values[0]) for v in checked]
 return {'angle_gap_acceptable':bool(gaps) and min(gaps)>=5-1e-8,'angle_gap_preferred':bool(gaps) and min(gaps)>=10-1e-8,'checked_angle_gaps_degrees':gaps,'comparison_count':len(checked),'first_larger_comparison':first}
