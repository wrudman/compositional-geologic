"""Unique vertex locators; extrema are optional descriptions, not eligibility rules."""
PREFERENCE_TEXT='Reference vertices may use any unique, readable locator, including explicit frame corners. Cardinal extrema require the existing 3% gap only when that description is used. Preserve the task’s path, direction, junction/meeting-point and workload constraints.'
def options(V,ids,owner,vertices=None):
 vertices=list(V.cv[owner] if vertices is None else vertices);result=[];w,h=V.m.bounds
 for v in vertices:
  x,y=v.p.x,v.p.y;corner=(abs(x)<1e-8 or abs(x-w)<1e-8) and (abs(y)<1e-8 or abs(y-h)<1e-8)
  if corner:
   desc=f"the {'bottom' if abs(y)<1e-8 else 'top'} {'left' if abs(x)<1e-8 else 'right'} corner of the frame"
  else:desc=ids.vertex(v,owner,no_angle=True)
  if desc:result.append((v,desc))
 return result
