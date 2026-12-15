"""Readable centroid cycle geometry and balanced start positions."""
import math
POLICY='Every centroid-cycle turn must be at least 5 degrees away from straight. Reject self-intersections. Require strictly convex cycles so local turns agree with the overall direction, and vary the starting location around the cycle. Preserve clockwise/counterclockwise balance and workload bounds.'
def assess(points):
 turns=[]
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 for i,b in enumerate(points):
  a=points[i-1];c=points[(i+1)%len(points)];u=(b[0]-a[0],b[1]-a[1]);v=(c[0]-b[0],c[1]-b[1]);turns.append(math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1])))
 intersects=False;n=len(points)
 for i in range(n):
  a,b=points[i],points[(i+1)%n]
  for j in range(i+1,n):
   if j in {(i+1)%n,(i-1)%n}:continue
   c,d=points[j],points[(j+1)%n]
   if cross(a,b,c)*cross(a,b,d)<=0 and cross(c,d,a)*cross(c,d,b)<=0:intersects=True
 center=(sum(p[0] for p in points)/n,sum(p[1] for p in points)/n)
 start_angle=math.atan2(points[0][1]-center[1],points[0][0]-center[0]);quadrant=int((start_angle%(2*math.pi))/(math.pi/2))
 return {'cycle_turn_degrees':turns,'cycle_turn_acceptable':all(abs(t)>=5-1e-8 for t in turns) and not intersects,'cycle_convex':all(t>0 for t in turns) or all(t<0 for t in turns),'cycle_start_quadrant':quadrant}
