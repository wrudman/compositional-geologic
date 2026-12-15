"""Search label centers more thoroughly; retain the renderer's font/mask checks."""
import math,heapq
import Graph
_LEGACY_LABEL_POINT=Graph.LetterPointFace

def label_point(face):
 vertices=list(dict.fromkeys(face.vertices));poly=[(v.p.x,v.p.y) for v in vertices];xmin=min(p[0] for p in poly);xmax=max(p[0] for p in poly);ymin=min(p[1] for p in poly);ymax=max(p[1] for p in poly)
 edges=list(zip(poly,poly[1:]+poly[:1]))
 def clearance(x,y):
  inside=False;best=float('inf')
  for (ax,ay),(bx,by) in edges:
   dx,dy=bx-ax,by-ay;den=dx*dx+dy*dy;t=max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/den)) if den else 0.;best=min(best,(x-ax-t*dx)**2+(y-ay-t*dy)**2)
   if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:inside=not inside
  d=math.sqrt(best);return d if inside else -d
 queue=[];serial=0
 def push(x,y,h):
  nonlocal serial
  d=clearance(x,y);serial+=1;heapq.heappush(queue,(-(d+h*math.sqrt(2)),serial,x,y,h,d))
 size=min(xmax-xmin,ymax-ymin)
 if size<=0:raise ValueError('degenerate_label_polygon')
 h=size/2;nx=max(1,math.ceil((xmax-xmin)/size));ny=max(1,math.ceil((ymax-ymin)/size))
 for i in range(nx):
  for j in range(ny):push(xmin+(i+.5)*size,ymin+(j+.5)*size,h)
 bx,by=(xmin+xmax)/2,(ymin+ymax)/2;bd=clearance(bx,by);count=0
 while queue and count<1600:
  neg,_,x,y,h,d=heapq.heappop(queue);count+=1
  if d>bd:bx,by,bd=x,y,d
  if -neg-bd<=.0006:continue
  h/=2
  for dx,dy in [(-h,-h),(h,-h),(-h,h),(h,h)]:push(x+dx,y+dy,h)
 if bd<=0:raise ValueError('no_interior_label_center')
 # Preserve the original seeded proposal as a fallback and retain exact mask checks.
 import DrawGraph
 from PIL import Image,ImageDraw
 legacy,legacy_d=_LEGACY_LABEL_POINT(face)
 candidates=[(Graph.Vector(bx,by),bd),(legacy,legacy_d)]
 for dx,dy in [(-.012,0),(.012,0),(0,-.012),(0,.012),(-.012,-.012),(.012,.012)]:
  x,y=bx+dx,by+dy;d=clearance(x,y)
  if d>0:candidates.append((Graph.Vector(x,y),d))
 mask=Image.new('L',(1000,1000),0);draw=ImageDraw.Draw(mask);draw.polygon(DrawGraph.FaceVertex2P(face),fill=255)
 best=None
 for point,d in candidates:
  coords=DrawGraph.V2P(point)
  for size in range(80 if d>.06 else 45,31,-1):
   font=DrawGraph.GetSystemFont(size);box=draw.textbbox(coords,face.letter,font=font,anchor='mm');box=(min(box[0]-12,coords[0]-22),box[1]-12,max(box[2]+12,coords[0]+22),box[3]+12)
   if mask.crop(box).getextrema()==(255,255):
    if best is None or size>best[0]:best=(size,point,d)
    break
 if best is not None:return best[1],best[2]
 return legacy,legacy_d
