import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from distance_comparison_constraints import MIN_REFERENCE_DISTANCE_RATIO
"""Independent coordinate checks for current review candidates, using adopted workload definitions."""
from pathlib import Path
import collections,json,math,re
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/five_region_HK_dataset_Nov27';EPS=1e-7

def run(dataset_name='dataset.json'):
 d=json.loads((OUT/dataset_name).read_text());issues=[];checks=collections.Counter();covered=collections.Counter()
 def check(ok,message):
  checks['assertions']+=1
  if not ok:issues.append(message)
 for raw_item in d['items']:
  from reference_label_numbering import internal
  x=internal(raw_item)
  cid=x['condition_id'];iid=x['item_id'];p=x['property_level'];feat=x['feature_level'];ev=x['evidence'];inp=x['question_inputs'];graph=json.loads((OUT/x['graph_path']).read_text());pts={v['id']:(v['x'],v['y']) for v in graph['vertices']};regions={f['label']:f['vertex_ids'] for f in graph['regions']}
  def cross(a,b):return a[0]*b[1]-a[1]*b[0]
  def sub(a,b):return a[0]-b[0],a[1]-b[1]
  def turn(a,b,c):return cross(sub(b,a),sub(c,b))
  def corners(vs):return [v for i,v in enumerate(vs) if abs(turn(pts[vs[i-1]],pts[v],pts[vs[(i+1)%len(vs)]]))>1e-9]
  cv={f:corners(vs) for f,vs in regions.items()}
  def onframe(v):return any(abs(t)<1e-8 or abs(t-1)<1e-8 for t in pts[v])
  def signedarea(ps):return sum(cross(a,b) for a,b in zip(ps,ps[1:]+ps[:1]))/2
  area={f:abs(signedarea([pts[v] for v in vs])) for f,vs in regions.items()}
  def center(vs):
   ps=[pts[v] for v in vs];pairs=list(zip(ps,ps[1:]+ps[:1]));a2=sum(cross(a,b) for a,b in pairs)
   return tuple(sum((a[k]+b[k])*cross(a,b) for a,b in pairs)/(3*a2) for k in (0,1))
  centers={f:center(vs) for f,vs in regions.items()}
  def edgelist(vs):return list(zip(vs,vs[1:]+vs[:1]))
  rawedges={f:set(edgelist(vs)) for f,vs in regions.items()};edge_ns={f:{g for g in regions if f!=g and any((b,a) in rawedges[g] for a,b in rawedges[f])} for f in regions}
  touch={f:{g for g in regions if f!=g and set(regions[f])&set(regions[g])} for f in regions};point_ns={f:touch[f]-edge_ns[f] for f in regions}
  def nsstr(ns):return ', '.join(sorted(ns)) or 'None'
  def dist(a,b):return math.dist(a,b)
  def segdist(v,a,b):
   dlt=sub(b,a);t=max(0,min(1,sum(c*z for c,z in zip(sub(v,a),dlt))/sum(c*c for c in dlt)))
   return dist(v,(a[0]+t*dlt[0],a[1]+t*dlt[1]))
  def extreme(f,axis,high=True):return (max if high else min)(cv[f],key=lambda v:pts[v][axis])
  def union(sources):
   all_edges=set.union(*(rawedges[f] for f in sources));boundary=[(a,b) for a,b in all_edges if (b,a) not in all_edges];nxt=dict(boundary);cycle=[boundary[0][0]]
   while nxt[cycle[-1]]!=cycle[0]:
    cycle.append(nxt[cycle[-1]])
    if len(cycle)>len(boundary):raise ValueError('Bad union cycle')
   check(len(cycle)==len(boundary),iid+': one union cycle');return cycle,set(corners(cycle)),set(boundary)
  def intangle(vs,v):
   i=vs.index(v);a,b,c=pts[vs[i-1]],pts[v],pts[vs[(i+1)%len(vs)]];u,w=sub(b,a),sub(c,b);t=math.atan2(cross(u,w),u[0]*w[0]+u[1]*w[1]);return math.pi-t
  def angle_direction(f,v):
   vs=regions[f];i=vs.index(v);b,c=pts[v],pts[vs[(i+1)%len(vs)]];a=(math.atan2(c[1]-b[1],c[0]-b[0])+intangle(vs,v)/2)%(2*math.pi);diff=[abs(math.atan2(math.sin(a-z),math.cos(a-z))) for z in [0,math.pi/2,math.pi,3*math.pi/2]];return ['Right','Up','Left','Down'][diff.index(min(diff))],min(diff)
  def inside(q,vs):
   yes=False
   for a,b in edgelist(vs):
    a,b=pts[a],pts[b]
    if segdist(q,a,b)<1e-9:return False
    if (a[1]>q[1])!=(b[1]>q[1]) and q[0]<(b[0]-a[0])*(q[1]-a[1])/(b[1]-a[1])+a[0]:yes=not yes
   return yes
  def crossed(a,b,lo=-1e6,hi=1e6):
   direction=sub(b,a);events=[lo,hi]
   for vs in regions.values():
    for u,v in edgelist(vs):
     u,v=pts[u],pts[v];e=sub(v,u);den=cross(direction,e)
     if abs(den)<1e-10:continue
     t=cross(sub(u,a),e)/den;s=cross(sub(u,a),direction)/den
     if lo<t<hi and -1e-8<=s<=1+1e-8:events.append(t)
   seq=[]
   for l,r in zip(sorted(set(events)),sorted(set(events))[1:]):
    if r-l<1e-8:continue
    q=(a[0]+direction[0]*(l+r)/2,a[1]+direction[1]*(l+r)/2);hit=[f for f,vs in regions.items() if inside(q,vs)]
    if len(hit)==1 and (not seq or seq[-1]!=hit[0]):seq.append(hit[0])
   return seq
  def good(ok,msg):check(ok,iid+': '+msg)
  try:
   good(len(regions)==x['region_count'],'recorded region count');good(sum(not onframe(v) for v in pts)==x['interior_vertex_count'],'distinct interior vertex count');good((OUT/x['diagram_path']).is_file(),'image exists');good('{' not in x['question'],'no unfilled placeholders');good(sum(area.values())>1-1e-6 and sum(area.values())<1+1e-6,'region areas cover frame');good(all(len(cv[f])==len(next(r['corner_vertex_ids'] for r in graph['regions'] if r['label']==f)) for f in regions) if all('corner_vertex_ids' in r for r in graph['regions']) else True,'corner counts');good(all(a>=x.get('generation_controls',{}).get('minimum_region_area',0)-EPS for a in area.values()),'minimum region area');covered[cid]+=1
   if cid in {'C-005','C-011'}:good(len(cv[inp['target_region']])==p==int(x['answer']),'direct count')
   if cid=='C-008':
    v=inp['vertex_id'];neighbors={b if a==v else a for es in rawedges.values() for a,b in es if v in (a,b)};good(len(neighbors)==feat==int(x['answer']),'frame corner incident edges')
   if cid=='C-006':
    f=inp['target_region'];v=inp['vertex_id'];ns={g for g in regions if g!=f and v in cv[g]};good(len(ns)==feat and nsstr(ns)==x['answer'],'other incident angles')
   if cid in {'C-003','C-009','C-012'}:
    f=inp['target_region'];ns=touch[f] if cid=='C-003' else point_ns[f] if cid=='C-009' else edge_ns[f];good(nsstr(ns)==x['answer'],'neighbor answer');good((len(ns)==feat) if cid=='C-003' else len(ns)==p,'neighbor workload')
   if cid in {'C-072','C-093','C-114'}:
    fs=inp['regions'];vsets={f:set(cv[f])|{v for v in regions[f] if sum(v in vs for vs in regions.values())+onframe(v)>=3} for f in fs};values={f:sum(onframe(v) for v in vsets[f]) if cid=='C-093' else len(cv[f]) for f in fs};total=sum(values.values());good(total==p and len(set(values.values()))==3,'summed workload and no ties');good(x['answer']==', '.join(sorted(fs,key=values.get)),'count ranking')
   if cid in {'C-074','C-095','C-116'}:
    a,b=inp['regions'];ca,cb=(sum(onframe(v) for v in cv[a]),sum(onframe(v) for v in cv[b])) if cid=='C-095' else (len(cv[a]),len(cv[b]));good(ca+cb==p,'two-region workload');good(x['answer']==('Yes' if ca==cb else 'No'),'count equality');good(cid!='C-095' or ca+cb>0,'zero-zero excluded')
   if cid in {'C-102','C-123'}:
    a,b=inp['regions'];rel=point_ns if cid=='C-102' else edge_ns;sa=rel[a]-{a,b};sb=rel[b]-{a,b};good(cid!='C-102' or bool(sa) and bool(sb),'C102 nonempty neighbor sets required by N');good(len(sa)+len(sb)==p and x['answer']==('Yes' if sa==sb else 'No'),'neighbor-set comparison');good(cid!='C-102' or bool(touch[a]&touch[b]),'common general neighbor')
   if cid in {'C-091','C-112','C-070','C-035'}:
    f=inp['target_region'];vs=cv[f];top=extreme(f,1);i=vs.index(top);cw=vs[i::-1]+vs[:i:-1]
    if cid=='C-091':
     start=inp['start_vertex_id'];i=vs.index(start);cw=vs[i::-1]+vs[:i:-1];j=cw.index(inp['end_vertex_id']);a,b=j-1,len(vs)-j-1;good(a+b==p and min(a,b)>=1 and a!=b,'boundary path counts');good(x['answer']==('Clockwise' if a>b else 'Counterclockwise'),'more-vertices direction')
    elif cid=='C-112':
     start=inp['start_vertex_id'];i=vs.index(start);walk=(vs[i::-1]+vs[:i:-1]) if inp.get('traversal_direction','Clockwise')=='Clockwise' else vs[i:]+vs[:i];good(walk.index(inp['end_vertex_id'])==p==int(x['answer']),'directed boundary edge count')
    elif cid=='C-070':
     allvs=regions[f];j=allvs.index(inp['start_vertex_id']);walk=(allvs[j::-1]+allvs[:j:-1]) if inp.get('traversal_direction','Clockwise')=='Clockwise' else allvs[j:]+allvs[:j];end=next(j for j,v in enumerate(walk[1:],1) if v in cv[f] and v in regions[inp['stop_region']]);good(sum(v in cv[f] for v in walk[1:end])==p==int(x['answer']),'first shared stop and angle count')
    else:
     path=ev['vertex_path'];dirs=['Right' if pts[b][0]>pts[a][0] else 'Left' for a,b in zip(path,path[1:])];good(len(dirs)==p and ', '.join(dirs)==x['answer'] and dirs[0]==inp['initial_direction'],'edge direction path')
   if cid in {'C-027','C-030','C-032','C-028'}:
    vs=inp['vertex_ids'];good(len(vs)==p and len(set(vs))==p,'distinct input vertices')
    if cid=='C-027':
     ref=pts[inp.get('reference_vertex_id',extreme(inp['reference_region'],0))];ds=[dist(ref,pts[v]) for v in vs];sd=sorted(ds);good(min(ds)>=.08*math.sqrt(2)-EPS and all(b/a>=MIN_REFERENCE_DISTANCE_RATIO-EPS for a,b in zip(sd,sd[1:])),'distance spacing');candidate_labels=re.findall(r'\bLet (v\d+) be\b',x['question'],flags=re.I)[1:];good(len(candidate_labels)==len(vs) and x['answer']==', '.join(candidate_labels[i] for i in sorted(range(len(vs)),key=lambda i:ds[i])),'distance ranking')
    elif cid=='C-030':
     xs=sorted(pts[v][0] for v in vs);good(all(b-a>=.05-EPS for a,b in zip(xs,xs[1:])),'horizontal gaps');good(x['answer']==', '.join(f'v{i+1}' for i in sorted(range(len(vs)),key=lambda i:pts[vs[i]][0])),'position order')
    elif cid=='C-032':
     ys=sorted(pts[v][1] for v in vs);good(ys[-1]-ys[-2]>=.05-EPS and not any(onframe(v) for v in vs),'height gap and no frame cues');good(x['answer']==f'v{max(range(len(vs)),key=lambda i:pts[vs[i]][1])+1}','highest point')
    else:good(x['answer']==('Counterclockwise' if signedarea([pts[v] for v in vs])>0 else 'Clockwise'),'vertex cycle orientation')
   if cid in {'C-090','C-111'}:
    f=inp['target_region'];a,b=inp['reference_regions'];pa,pb=map(pts.get,inp['reference_vertex_ids']);ds=[(dist(pts[v],pa),dist(pts[v],pb)) for v in cv[f]] if cid=='C-090' else [(segdist(pa,pts[u],pts[v]),segdist(pb,pts[u],pts[v])) for u,v in edgelist(cv[f])];good(len(ds)==p and sum(a<b for a,b in ds)==int(x['answer']),'closer-candidate count');good(cid!='C-090' or all(min(a,b)>0 and max(a,b)/min(a,b)>=MIN_REFERENCE_DISTANCE_RATIO-EPS for a,b in ds),'reference distance ratio')
   if cid=='C-034':
    vs=inp['vertex_ids'];rows=[[segdist(pts[v],pts[a],pts[b]) for v in vs] for a,b in inp['edges']];good(len(rows)==p and len(vs)==3,'H-K: variable reference edges and three fixed candidate vertices');rankings=[', '.join(f'v{j+1}' for j in sorted(range(3),key=lambda j:row[j])) for row in rows];ans=rankings[0] if len(rows)==1 else '; '.join(f'e{i+1}: '+row for i,row in enumerate(rankings));good(ans==x['answer'],'per-edge finite-edge distance rankings')
   if cid in {'C-037','C-107','C-109','C-039'}:
    es=inp['edges'];good(len(es)==p,'edge input count');lengths=[dist(pts[a],pts[b]) for a,b in es]
    if cid=='C-039':
     y=max(pts[es[0][0]][1],pts[es[0][1]][1]);ans=', '.join(f'e{i+1}' for i,(a,b) in enumerate(es) if i and min(pts[a][1],pts[b][1])>y+1e-8) or 'None';ans=('Yes' if ans!='None' else 'No') if len(es)==2 else ans;good(ans==x['answer'],'entirely above')
    elif cid=='C-109':good(x['answer']==f'e{max(range(len(es)),key=lambda i:lengths[i])+1}','longest edge')
    else:good(x['answer']==', '.join(f'e{i+1}' for i in sorted(range(len(es)),key=lambda i:lengths[i])),'edge ranking')
   if cid=='C-092':
    a,b=map(pts.get,inp['source_edge']);vs=inp['candidate_vertex_ids'];hits=sum(abs(cross(sub(b,a),sub(pts[v],a)))<1e-9 for v in vs);good(len(vs)==p and hits==int(x['answer']) and not set(vs)&set(inp['source_edge']),'specified vertices on line')
   if cid in {'C-050','C-057','C-099','C-120','C-113'}:
    a,b=map(pts.get,inp['source_edge']);seq=crossed(a,b);ns=set(seq)
    if cid=='C-050':good(len(ns)==p==int(x['answer']) and len(seq)==len(ns),'interior regions crossed')
    elif cid=='C-113':
     counts={f:len(cv[f]) for f in ns};good(len(ns)==3 and sum(counts.values())==p and max(counts,key=counts.get)==x['answer'],'largest edge count among crossed regions')
    else:
     f=inp['target_region'];rel=point_ns[f] if cid=='C-099' else edge_ns[f] if cid=='C-120' else touch[f];good(nsstr(ns&rel)==x['answer'],'intersection of crossed regions and neighbors');good((len(ns)==p and len(rel)==feat) if cid in {'C-057','C-099','C-120'} else False,'intersection workloads')
   if cid=='C-036':
    seqs=[crossed(pts[a],pts[b]) for a,b in inp['edges']];ans=nsstr(set().union(*(set(seq) for seq in seqs)));good(len(seqs)==p and ans==x['answer'],'deduplicated union of interior region sets')
   if cid=='C-042':
    f=inp['start_region'];a=centers[f];seq=crossed(a,(a[0]+1,a[1]),0,2);good(inside(a,regions[f]) and seq[0]==f and len(set(seq))==p,'ray begins in named region');good(max(set(seq),key=area.get)==x['answer'],'largest crossed region')
   if cid=='C-049':
    f=inp['start_region'];a=pts[inp.get('start_vertex_id',extreme(f,1,False))];seq=crossed(a,(a[0]-1,a[1]),0,2);stop=seq.index(inp['stop_region']);good(len(set(seq[:stop]))==p==int(x['answer']),'distinct regions before stop')
   if cid in {'C-044','C-046','C-016','C-013','C-014','C-048','C-060'}:
    fs=inp.get('candidate_regions',inp.get('cycle_regions',[]));good(len(fs)==p,'candidate region count')
    if cid in {'C-044','C-046'}:
     ans=max(fs,key=area.get) if cid=='C-046' else ', '.join(sorted(fs,key=area.get));good(ans==x['answer'],'area ranking')
    elif cid=='C-016':good(', '.join(sorted(fs,key=lambda f:centers[f][0]))==x['answer'],'center horizontal ranking')
    elif cid=='C-013':
     r=centers[inp['reference_region']];good(', '.join(sorted(fs,key=lambda f:dist(centers[f],r)))==x['answer'],'centroid distance ranking')
    elif cid=='C-014':good(x['answer']==('Counterclockwise' if signedarea([centers[f] for f in fs])>0 else 'Clockwise'),'centroid cycle orientation')
    elif cid=='C-048':
     a,b=inp['reference_regions'];pa,pb=map(pts.get,inp['reference_vertex_ids']);good(sum(dist(centers[f],pa)<dist(centers[f],pb) for f in fs)==int(x['answer']),'closer-centroid count')
    else:
     counts={f:len(touch[f]) for f in fs};good(sum(counts.values())/len(fs)==feat and max(counts,key=counts.get)==x['answer'] and list(counts.values()).count(max(counts.values()))==1,'neighbor mean and unique maximum')
   if cid=='C-097':
    f=inp['target_region'];r=pts[inp['reference_vertex_id']];ds={g:dist(r,pts[next(iter(set(regions[f])&set(regions[g])))]) for g in point_ns[f]};sd=sorted(ds.values());good(len(ds)==p and feat is None and min(ds,key=ds.get)==x['answer'] and sd[0]>0 and sd[1]/sd[0]>=MIN_REFERENCE_DISTANCE_RATIO-EPS,'nearest contact')
   if cid=='C-100':
    f=inp['target_region'];ys={g:pts[next(iter(set(regions[f])&set(regions[g])))][1] for g in point_ns[f]};sy=sorted(ys.values());good(len(ys)==p and feat is None and all(b-a>=.08-EPS for a,b in zip(sy,sy[1:])),'contact heights and workloads');good(', '.join(sorted(ys,key=ys.get,reverse=True))==x['answer'],'contact height order')
   if cid in {'C-056','C-098','C-119'}:
    f=inp['target_region'];good(inp['start_vertex_id'] in regions[f],'start belongs to target boundary')
    if cid=='C-056':good(len(ev['encounter_sequence'])==p and ', '.join(ev['encounter_sequence'])==x['answer'],'encounter count and recorded sequence')
    elif cid=='C-119':good(len(ev['encounter_sequence'])==p and ', '.join(ev['encounter_sequence'])==x['answer'],'edge walk workload and recorded sequence')
    else:good(len(point_ns[f])==p and set(x['answer'].split(', '))==point_ns[f],'vertex-only walk workload and membership')
   if cid=='C-121':
    f=inp['target_region'];fs=inp['candidate_regions'];good(len(fs)==p and set(fs)==edge_ns[f] and feat is None,'candidate and qualifying counts')
   if cid=='C-118':good(len(edge_ns[inp['target_region']])==p and len(ev['midpoint_distances'])==p,'actual compared shared-edge workload (one unambiguous edge per neighbor)')
   if cid in {'C-065','C-067','C-025'}:
    group=inp['angles'];vals=[intangle(regions[a['region']],a['vertex_id']) for a in group];good(len(vals)==p,'angle input count')
    if cid=='C-065':good(', '.join(f'a{i+1}' for i in sorted(range(len(vals)),key=lambda i:vals[i]))==x['answer'],'angle size ranking')
    elif cid=='C-067':good(f'a{max(range(len(vals)),key=lambda i:vals[i])+1}'==x['answer'],'largest angle')
    else:
     ds=[angle_direction(a['region'],a['vertex_id']) for a in group];good(all(v<=math.radians(15)+EPS for a,v in ds) and x['answer']==('Yes' if len({a for a,v in ds})==1 else 'No'),'angle opening directions')
   if cid=='C-021':
    f=inp['target_region'];v=max(cv[f],key=lambda v:intangle(regions[f],v));direc,tol=angle_direction(f,v);good(len(cv[f])==p and direc==x['answer'] and tol<=math.radians(15)+EPS,'widest-angle direction')
   if cid in {'C-017','C-024','C-031','C-038','C-045','C-059','C-073','C-080','C-094','C-101','C-108','C-115','C-122'}:
    fs=inp['source_regions'];ub,uc,ue=union(fs);exterior=set(regions)-set(fs);edgens={g for g in exterior if any((b,a) in rawedges[g] for a,b in ue)};allns={g for g in exterior if set(ub)&set(regions[g])};ponly=allns-edgens
    if cid in {'C-073','C-115'}:good(len(uc)==p==int(x['answer']),'union edge/angle count')
    elif cid=='C-017':good(len(fs)==p and x['answer']==('Yes' if all(turn(pts[ub[i-1]],pts[v],pts[ub[(i+1)%len(ub)]])>=-EPS for i,v in enumerate(ub)) else 'No'),'union convexity')
    elif cid=='C-024':
     v=max(uc,key=lambda v:intangle(ub,v));axis=0 if inp['extremum'] in {'leftmost','rightmost'} else 1;chosen=(max if inp['extremum'] in {'rightmost','topmost'} else min)(uc,key=lambda z:pts[z][axis]);good(len(fs)==p and x['answer']==('Yes' if v==chosen else 'No'),'widest union angle at extremal vertex')
    elif cid=='C-031':
     vs=inp['input_vertex_ids'];good(len(fs)==p+1 and len(set(vs))==p,'meeting point count');answer=(', '.join(f'v{i+1}' for i,v in enumerate(vs) if v in uc) or 'None') if len(vs)>1 else ('Yes' if vs[0] in uc else 'No');good(x['answer']==answer,'union vertex survival')
    elif cid in {'C-058','C-059'}:good(len(fs)==p and len(allns)==feat and nsstr(allns)==x['answer'],'union touching regions and workloads')
    elif cid in {'C-101','C-122'}:good(len(ponly if cid=='C-101' else edgens)==p and len(fs)==2 and nsstr(ponly if cid=='C-101' else edgens)==x['answer'],'outside union neighbors')
    elif cid=='C-094':
     src=set.union(*(set(cv[f])|{v for v in regions[f] if sum(v in vv for vv in regions.values())+onframe(v)>=3} for f in fs));surv=uc|{v for v in ub if len({'U' if f in fs else f for f in regions if v in regions[f]}|({'Outside'} if onframe(v) else set()))>=3};good(len(src)==p and len(src-surv)==int(x['answer']),'distinct vertices with junction definition')
    elif cid=='C-045':
     union_label=re.search(r'\bLet (U\d*) be the union\b',x['question']).group(1);vals={union_label:sum(area[f] for f in fs)}|{f:area[f] for f in inp['other_regions']};good(len(vals)==p and ', '.join(sorted(vals,key=vals.get))==x['answer'],'union area ranking')
    elif cid=='C-108':
     a=max(dist(pts[u],pts[v]) for u,v in edgelist(list(v for v in ub if v in uc)));g=inp['comparison_region'];b=max(dist(pts[u],pts[v]) for u,v in edgelist(cv[g]));good(len(uc)==p and len(cv[g])==4 and x['answer']==('Yes' if a>b else 'No'),'longest union versus region edge')
   if cid=='C-043':
    f=inp['target_region']
    pieces=[[pts[v] for v in regions[f]]]
    cutlines=[(pts[a],pts[b]) for a,b in inp['cut_edges']]
    for a,b in cutlines:
     new=[];direction=sub(b,a)
     for poly in pieces:
      for sign in [1,-1]:
       result=[]
       for u,v in zip(poly,poly[1:]+poly[:1]):
        du=sign*cross(direction,sub(u,a));dv=sign*cross(direction,sub(v,a))
        if du>=-1e-9:result.append(u)
        if (du>1e-9 and dv<-1e-9) or (du<-1e-9 and dv>1e-9):
         t=du/(du-dv);result.append((u[0]+t*(v[0]-u[0]),u[1]+t*(v[1]-u[1])))
       if len(result)>=3 and abs(signedarea(result))>1e-8:new.append(result)
     pieces=new
    good(len(pieces)==p,'independent cut-piece count')
    winner=max(pieces,key=lambda poly:abs(signedarea(poly)));q=(sum(v[0] for v in winner)/len(winner),sum(v[1] for v in winner)/len(winner));sides=[]
    for i,(a,b) in enumerate(cutlines):
     dx,dy=sub(b,a)
     if abs(dx)>=abs(dy):side='above' if q[1]>a[1]+dy*(q[0]-a[0])/dx else 'below'
     else:side='left' if q[0]<a[0]+dx*(q[1]-a[1])/dy else 'right'
     sides.append(f'{side} L{i+1}')
    if len(cutlines)==1:answer=sides[0].split()[0].capitalize();good(answer==x['answer'],'independent single-line side answer')
    else:
     boundary=[]
     for i,(a,b) in enumerate(cutlines):
      direction=sub(b,a)
      if any(dist(u,v)>EPS and abs(cross(direction,sub(u,a)))<1e-8 and abs(cross(direction,sub(v,a)))<1e-8 for u,v in zip(winner,winner[1:]+winner[:1])):boundary.append(f'L{i+1}')
     good(set(boundary)==set(re.findall(r'L\d+',x['answer'])),'independent positive-length boundary-line answer')
    good(len(ev['piece_areas'])==p and all(a>0 for a in ev['piece_areas']) and abs(sum(ev['piece_areas'])-area[f])<1e-6 and list(ev['piece_areas']).count(max(ev['piece_areas']))==1,'positive pieces, area conservation, unique largest')
   if cid=='C-063':
    f=inp['target_region'];vs=cv[f];start=vs.index(inp['reference_vertex_id']);step=-1 if inp['traversal_direction']=='Clockwise' else 1;walk=[vs[(start+step*j)%len(vs)] for j in range(len(vs))];vals=[math.degrees(intangle(regions[f],z)) for z in walk];first=next((j for j in range(1,len(vals)) if vals[j]>vals[0]+1e-7),None);work=first if first is not None else len(vals)-1;answer='None' if first is None else f'a{first+1}'
    good(work==p and x['answer']==answer,'actual angle-comparison workload and first-larger answer');good(all(abs(vals[j]-vals[0])>=5-1e-7 for j in range(1,work+1)),'every checked angle differs by at least five degrees')
   if cid=='C-106':
    f=inp['target_region'];ref=inp['reference_edge'];sources=inp['extension_edges'];geometric={frozenset(e) for e in edgelist(cv[f])};good(len(sources)+1==p and all(frozenset(e) in geometric for e in [ref]+sources) and len({frozenset(e) for e in [ref]+sources})==p,'distinct original source edges and comparison count');vals=[dist(pts[ref[0]],pts[ref[1]])]
    for edge in sources:
     a,b=[pts[z] for z in edge];a,b=(a,b) if a[0]<b[0] else (b,a);dx,dy=b[0]-a[0],b[1]-a[1];good(dx>EPS,'extension source is nonvertical')
     if dx<=EPS:continue
     times=[(graph['bounds'][0]-b[0])/dx]
     if dy>EPS:times.append((graph['bounds'][1]-b[1])/dy)
     elif dy<-EPS:times.append(-b[1]/dy)
     t=min(times);length=t*math.hypot(dx,dy);vals.append(length);mid=(b[0]+t*dx/2,b[1]+t*dy/2);good(length>=.05*math.hypot(*graph['bounds'])-EPS and all(EPS<z<bound-EPS for z,bound in zip(mid,graph['bounds'])),'added part is visible and stays inside frame')
     for es in rawedges.values():
      for u,w in es:
       endpoint_a,endpoint_b=pts[u],pts[w]
       if abs(cross((dx,dy),sub(endpoint_a,b)))<1e-9 and abs(cross((dx,dy),sub(endpoint_b,b)))<1e-9:
        den=dx*dx+dy*dy;ts=[sum(x*y for x,y in zip(sub(z,b),(dx,dy)))/den for z in [endpoint_a,endpoint_b]];good(min(t,max(ts))-max(0,min(ts))<=1e-9,'added segment has no positive-length boundary overlap')
    ranked=sorted(vals);winner=max(range(len(vals)),key=vals.__getitem__);answer='e1' if winner==0 else f's{winner+1}';good(x['answer']==answer and ranked[-1]/ranked[-2]>=1.2-1e-7,'original-versus-added winner and minimum ratio')
   if cid=='C-104':
    a,b=map(pts.get,inp['source_edge']);vals=[dist(a,b)]+[dist(pts[a],pts[b]) for a,b in inp['vertex_pairs']];i=max(range(len(vals)),key=lambda i:vals[i]);ans='e1' if i==0 else f'd{i}';good(len(vals)==p+1 and ans==x['answer'],'reference edge versus pair distances')
  except Exception as error:issues.append(iid+': validator error '+repr(error))
 from physical_geometry_signature_Dec14 import signature
 ids=[signature(json.loads((OUT/x['graph_path']).read_text())) for x in d['items']];check(len(ids)==len(set(ids)),'Distinct map per example');check(d['specifications']['C-034']['I']=='1–3','C034 restored to William H-K bounds');check(all((OUT/x['graph_path']).exists() for x in d['items']),'Every stored item has a graph')
 result={'examples':len(d['items']),'types_checked':len(covered),'assertions':checks['assertions'],'issues':issues,'coverage':dict(covered),'scope':'Independent coordinates, topology-derived neighbors, counts, unions, distances, rankings, directions and selected explicit constraints. Recorded traversal sequences are checked for workload/membership, not independently rederived at multi-region angular ties. Exact natural-language identifiability and perceptual difficulty still require manual review.'}
 (OUT/('validation.json' if dataset_name=='dataset.json' else 'validation_global_candidates.json')).write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='coverage'},indent=2))
 return result
if __name__=='__main__':
 import sys
 OUT=Path(sys.argv[1]).resolve()
 raise SystemExit(bool(run()['issues']))
