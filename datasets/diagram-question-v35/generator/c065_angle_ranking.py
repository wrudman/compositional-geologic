"""Full-angle-order readability, independent of boundary turn thresholds."""
POLICY='Every adjacent pair of angles in the complete size ordering must differ by at least 5 degrees. Prefer every adjacent gap to be at least 10 degrees; smaller valid gaps receive lower sampling priority. Workload bounds and other filters remain unchanged.'
def assess(values):
 ordered=sorted(values);gaps=[b-a for a,b in zip(ordered,ordered[1:])]
 return {'angle_ranking_acceptable':bool(gaps) and min(gaps)>=5-1e-8,'angle_ranking_preferred':bool(gaps) and min(gaps)>=10-1e-8,'adjacent_angle_gaps_degrees':gaps}
