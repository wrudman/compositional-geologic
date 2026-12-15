"""Find a label anchor by checking every pixel against the renderer's padded glyph box."""
import numpy as np
from PIL import Image,ImageDraw
import DrawGraph,Graph

def label_point(face):
    mask=Image.new('L',(1000,1000))
    draw=ImageDraw.Draw(mask)
    draw.polygon(DrawGraph.FaceVertex2P(face),fill=1)
    integral=np.pad(np.asarray(mask,dtype=np.int32),((1,0),(1,0))).cumsum(0).cumsum(1)
    for size in range(80,31,-2):
        l,t,r,b=draw.textbbox((0,0),face.letter,font=DrawGraph.GetSystemFont(size),anchor='mm')
        l,t,r,b=min(l-12,-22),t-12,max(r+12,22),b+12
        w,h=r-l,b-t
        area=integral[h:,w:]-integral[:-h,w:]-integral[h:,:-w]+integral[:-h,:-w]
        ys,xs=np.where(area==w*h)
        if xs.size:
            i=xs.size//2
            x,y=int(xs[i])-l,int(ys[i])-t
            point=Graph.Vector((x+.25-100)/800,(900-y-.25)/800)
            vertices=[(v.p.x,v.p.y) for v in face.vertices]
            def distance(edge):
                a,b=map(np.asarray,edge)
                delta=b-a
                pos=np.array([point.x,point.y])-a
                return np.linalg.norm(pos-delta*np.clip(np.dot(pos,delta)/max(np.dot(delta,delta),1e-20),0,1))
            return point,min(map(distance,zip(vertices,vertices[1:]+vertices[:1])))
    raise ValueError('No pixel anchor fits the minimum padded glyph')
