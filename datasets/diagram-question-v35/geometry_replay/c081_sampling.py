"""Soft difficulty preference and stratified location/answer targets for C081."""
PREFERENCE_TEXT='Prefer small incident-angle count differences and a mix of frame/frame, interior/interior, and mixed reference pairs. Balance v1/v2 winners within each local × global setting where feasible; avoid a consistent location-to-answer shortcut. Retain unequal counts, 180-degree exclusion, bounds and extremal gaps.'
class ComparisonQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng,allowed):
  counts=self.counts.setdefault(key,{})
  for choice in allowed:counts.setdefault(choice,0)
  minimum=min(counts[c] for c in allowed)
  return rng.choice([c for c in allowed if counts[c]==minimum])
 def record_selected(self,key,item):
  ev=item['evidence'];choice=(tuple(ev['reference_locations']),item['answer']);counts=self.counts.setdefault(key,{})
  counts[choice]=counts.get(choice,0)+1
