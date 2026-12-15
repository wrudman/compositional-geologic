from extremal_vertex_clarity import inspect_question, MIN_EXTREMAL_GAP_FRACTION
"""Textual input identification, separate from diagram annotation."""
import math,re
import Questions as Q
from taxonomy_geometry_20261112 import xy,angle,sector_angle,labels

class TextIdentifiers:
    def __init__(self,view):
        self.V=view;self.vertices=list(view.m.vertices);self.checks=[];self.edge_checks={}
        self.options={v:list(dict.fromkeys(Q.vertexIdentifiers(v))) for v in self.vertices}
        self.reverse={}
        for v,texts in self.options.items():
            for t in texts:self.reverse.setdefault(t,set()).add(v)
    def point(self,p):
        matches=[v for v in self.vertices if math.dist(xy(v),p)<1e-9]
        return matches[0] if len(matches)==1 else None
    def vertex(self,v,owner=None,no_angle=False,prefer_owner=False):
        if prefer_owner and owner is not None:
            from angle_owner_wording import own_locator
            text=own_locator(v.num,owner.letter,{w.num:xy(w) for w in self.vertices},{f.letter:[w.num for w in self.V.bound[f]] for f in self.V.fs},self.V.m.bounds)
            if text:
                self.checks.append({'kind':'vertex','description':text,'expected_vertex_id':v.num,'unique':True})
                return text
        choices=[]
        if owner is not None:choices+=Q.faceExtremeVertexID(v,owner,not no_angle)
        choices+=self.options[v]
        for text in dict.fromkeys(choices):
            if no_angle and 'angle' in text.lower():continue
            if any(not r['valid'] for r in inspect_question(text,{f.letter:[w.num for w in self.V.cv[f]] for f in self.V.fs},{w.num:xy(w) for w in self.vertices},self.V.m.bounds)):continue
            # Every referring expression must identify precisely one point.
            if self.reverse.get(text,set())=={v}:
                self.checks.append({'kind':'vertex','description':text,'expected_vertex_id':v.num,'unique':True})
                return text
        # A unique region junction remains a valid fallback when angle-only
        # identifiers are excluded or extrema do not uniquely locate the vertex.
        return self.meeting(v)
    def meeting(self,v):
        texts=Q.faceMeetingID(v)
        for text in texts:
            signature={f.letter for f in v.faces if f.bounded};side=Q.frameEdgeForVertex(v)
            matches=[w for w in self.vertices if {f.letter for f in w.faces if f.bounded}==signature and Q.frameEdgeForVertex(w)==side]
            if matches==[v] or len(matches)==1 and matches[0] is v:
                self.checks.append({'kind':'junction','description':text,'expected_vertex_id':v.num,'unique':True});return text
        return None
    def edge(self,owner,e,require_bounded_neighbor=False,prefer_owner=False):
        V=self.V;endpoint_descriptions=None
        if require_bounded_neighbor and (len(e['meets'])!=1 or not next(iter(e['meets'])).bounded):return None
        # "meets region E" also matches an edge bordering E and another region.
        # Equality of neighbor sets therefore does not establish uniqueness.
        matches=[x for x in V.edges[owner] if e['meets']<=x['meets']]
        if len(e['meets'])==1:
            other=next(iter(e['meets']))
            if other.bounded:text=f'the edge of {owner.letter} that meets region {other.letter}' if len(matches)==1 else None
            else:
                a,b=xy(e['a']),xy(e['b']);side=next((name for axis,value,name in [(0,0,'left'),(0,1,'right'),(1,0,'bottom'),(1,1,'top')] if abs(a[axis]-value)<1e-8 and abs(b[axis]-value)<1e-8),None)
                if side is None:return None
                axis,value=next((axis,value) for axis,value,name in [(0,0,'left'),(0,1,'right'),(1,0,'bottom'),(1,1,'top')] if name==side)
                matches=[x for x in V.edges[owner] if all(abs(xy(v)[axis]-value)<1e-8 for v in (x['a'],x['b']))]
                text=f'the edge of {owner.letter} on the {side} edge of the frame' if len(matches)==1 else None
        else:
            named=sorted(g.letter if g.bounded else 'Outside' for g in e['meets'])
            text=f'the edge of {owner.letter} that borders '+labels(named) if len(matches)==1 else None
        if text is None:
            first=self.vertex(e['a'],owner,no_angle=True,prefer_owner=prefer_owner);second=self.vertex(e['b'],owner,no_angle=True,prefer_owner=prefer_owner)
            if not first or not second or first==second:return None
            text=f'the edge of {owner.letter} between {first} and {second}'
            endpoint_descriptions=[first,second]
        record={'kind':'edge','description':text,'owner':owner.letter,'endpoint_ids':[e['a'].num,e['b'].num],'unique':True,'endpoint_descriptions':endpoint_descriptions}
        self.checks.append(record);self.edge_checks[text]=record
        return text
    def mark_edge(self,m,require_shared=True):
        candidates=[]
        for f in self.V.fs:
            for e in self.V.edges[f]:
                if (math.dist(xy(e['a']),m['a'])<1e-9 and math.dist(xy(e['b']),m['b'])<1e-9) or (math.dist(xy(e['b']),m['a'])<1e-9 and math.dist(xy(e['a']),m['b'])<1e-9):
                    candidates.append((f,e))
        if m.get('owner'):candidates.sort(key=lambda pair:pair[0].letter!=m['owner'])
        for f,e in candidates:
            text=self.edge(f,e,require_shared)
            if text:return text
        return None
    def mark_angle(self,m):
        v=self.point(m['p'])
        if v is None:return None
        owners=[f for f in self.V.fs if v in self.V.cv[f] and abs(math.atan2(math.sin(sector_angle(f,v)-m['direction']),math.cos(sector_angle(f,v)-m['direction'])))<1e-7]
        if len(owners)!=1:return None
        f=owners[0];text=self.vertex(v,f,no_angle=True)
        if text:
            self.checks.append({'kind':'angle','owner':f.letter,'expected_vertex_id':v.num,'vertex_description':text,'unique':True})
            return f'the interior angle of region {f.letter} at {text}'
        return None
    def restore(self,cid,q,inputs):
        self.checks=[];decl=[]
        if cid in {'C-063','C-065'}:
            angle_inputs=[m for m in inputs if m['kind']=='angle']
            if not angle_inputs:return None
            owner=self.V.by[angle_inputs[0]['owner']];verts=[self.point(m['p']) for m in angle_inputs]
            if any(v is None for v in verts) or len(set(verts))!=len(verts):return None
            if set(verts)!=set(self.V.cv[owner]):return None
            if not set(verts)<=set(self.V.cv[owner]):return None
            for i,(m,v) in enumerate(zip(angle_inputs,verts)):
                if cid=='C-065' and i==0:
                    if math.dist(xy(v),(1,0))>1e-9:return None
                    text='the vertex at the bottom right of the overall diagram'
                    self.checks.append({'kind':'frame_corner','point':[1,0],'expected_vertex_id':v.num,'unique':True})
                elif cid=='C-065' and i==1:
                    text=self.meeting(v)
                    if text is None or abs(v.p.x-1)>1e-9:return None
                elif i<4:
                    choices=[(0,False,'leftmost'),(1,False,'bottommost'),(0,True,'rightmost'),(1,True,'topmost')]
                    axis,high,word=choices[i] if cid=='C-063' else (1,True,'topmost') if i==2 else (0,False,'leftmost')
                    values=[xy(w)[axis] for w in self.V.cv[owner]];extreme=(max if high else min)(values)
                    matches=[w for w in self.V.cv[owner] if abs(xy(w)[axis]-extreme)<1e-9]
                    if matches!=[v] and (len(matches)!=1 or matches[0] is not v):return None
                    text=f'the {word} vertex of {owner.letter}'
                    if any(not r['valid'] for r in inspect_question(text,{owner.letter:[w.num for w in self.V.cv[owner]]},{w.num:xy(w) for w in self.vertices},self.V.m.bounds)):return None
                    self.checks.append({'kind':'region_extreme','owner':owner.letter,'axis':axis,'high':high,'expected_vertex_id':v.num,'unique':True})
                else:
                    remaining=set(self.V.cv[owner])-set(verts[:i])
                    if remaining=={v}:
                        text=f'the remaining vertex of {owner.letter}'
                        self.checks.append({'kind':'remaining_vertex','owner':owner.letter,'excluded_vertex_ids':[w.num for w in verts[:i]],'expected_vertex_id':v.num,'unique':True})
                    else:
                        text=self.vertex(v,owner,no_angle=True)
                        if text is None:return None
                decl.append(f'Let {m["label"]} be the interior angle of region {owner.letter} at {text}.')
            if cid=='C-063':
                task=q
            else:task='Order '+labels(m['label'] for m in angle_inputs)+' from smallest to largest.'
            return ' '.join(decl+[task]),list(self.checks)
        if cid=='C-079':
            a=next((m for m in inputs if m['kind']=='angle'),None)
            if a is None:return None
            v=self.point(a['p']);text=self.meeting(v) if v else None
            if text is None:return None
            textq=f'Let a₁ be the interior angle of region {a["owner"]} at {text}. Starting from a₁ and going clockwise around that vertex, list, in order, the other labeled regions that have an interior angle there. Do not count a point where the boundary continues straight (180°).'
            return textq,list(self.checks)
        # Every old "marked" reference is replaced by an explicit referring
        # expression. Already complete source-style locators are left intact.
        for m in inputs:
            label=m['label']
            if m['kind']=='edge':
                text=self.mark_edge(m,cid!='C-107')
                if text is None:return None
                if re.search(r'Let '+re.escape(label)+r' be (?!the marked)',q):continue
                decl.append(f'Let {label} be {text}.')
            elif m['kind']=='point':
                if label.startswith('c'):continue # centroid is already defined
                if label not in q:continue
                if cid in {'C-031','C-032','C-048','C-066','C-070','C-081','C-090','C-091','C-112'}:continue
                v=self.point(m['p'])
                if v is None:return None
                text=self.vertex(v)
                if text is None:return None
                complete=re.search(r'Let '+re.escape(label)+r' be (?!the marked)([^.]+)',q)
                if complete and 'marked' not in complete.group(0):continue
                if cid in {'C-079','C-080','C-056','C-098','C-119'}:
                    text=self.meeting(v) or text
                decl.append(f'Let {label} be {text}.')
            elif m['kind']=='angle':
                if cid in {'C-006','C-021','C-025','C-067'}:continue
                if re.search(r'Let '+re.escape(label)+r' be (?!the marked)',q):continue
                text=self.mark_angle(m)
                if text is None:return None
                decl.append(f'Let {label} be {text}.')
        # Declarations above now carry the exact geometry originally held by
        # the annotations. Remove obsolete placeholder declarations only.
        q=re.sub(r'Let (?:v₁|v1) be the marked vertex\.\s*','',q)
        q=re.sub(r'Let v₁ be the marked point on U’s boundary where [^.]+\.\s*','',q)
        q=re.sub(r'Let e₁ be the marked edge of region [A-Z]\.\s*','',q)
        q=q.replace('Starting at the marked point v₁','Starting at v₁').replace('Starting at the marked vertex v₁','Starting at v₁')
        q=q.replace('the marked vertices','vertices').replace('the marked vertex','vertex').replace('the marked edges','edges').replace('the marked edge','edge').replace('Which marked edge','Which edge')
        q=q.replace('as marked','as described').replace(', marked a1–a',', named a1–a')
        q=re.sub(r'The marked angles (a1–a\d+) belong to region ([A-Z])\.\s*','',q)
        q=re.sub(r'The marked edges (e1–e\d+) belong to region ([A-Z])\.\s*','',q)
        if cid in {'C-065','C-107'}:
            names=[m['label'] for m in inputs if m['kind']==('angle' if cid=='C-065' else 'edge')]
            q=q.replace('Order them','Order '+labels(names))
        q=q.replace('at the marked vertex v₁','at v₁').replace('at the interior junction v₁','at v₁')
        if re.search(r'\bmarked\b',q,re.I):return None
        return ' '.join(decl+[q]),list(self.checks)

def left_frame_starts(V,f):
    result=[]
    for v in V.bound[f]:
        if abs(v.p.x)>1e-9:continue
        others={g for g in v.faces if g.bounded}
        if len(others)!=2 or f not in others:continue
        other=next(iter(others-{f}))
        matching=[w for w in V.bound[f] if abs(w.p.x)<1e-9 and {g for g in w.faces if g.bounded}==others]
        if len(matching)==1:result.append((v,other))
    return result
