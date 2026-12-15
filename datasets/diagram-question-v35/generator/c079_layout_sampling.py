"""Prefer less axis-aligned and less right-angled C079 junctions; no exclusions."""
import math
PREFERENCE_TEXT='Prefer less regular C-079 layouts, avoiding repeated axis-aligned junctions and several right-angle sectors. This is a sampling preference, not a hard geometric restriction; preserve local bounds and all identification/filter checks.'
def regularity_score(origin,neighbors):
 rays=sorted(set(round(math.atan2(y-origin[1],x-origin[0])%(2*math.pi),10) for x,y in neighbors))
 if not rays:return (1.,1.)
 tolerance=math.radians(10)
 axis_fraction=sum(min(t%(math.pi/2),math.pi/2-t%(math.pi/2))<=tolerance for t in rays)/len(rays)
 sectors=[(b-a)%(2*math.pi) for a,b in zip(rays,rays[1:]+rays[:1])]
 right_fraction=sum(abs(a-math.pi/2)<=tolerance for a in sectors)/len(sectors)
 return axis_fraction,right_fraction
