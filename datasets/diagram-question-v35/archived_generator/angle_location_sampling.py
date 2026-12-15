"""Soft angle-candidate location preferences; no geometric exclusions."""
POLICY='Reduce frame-corner right-angle candidates; favor interior vertices and angles at oblique boundary intersections. Keep frame examples as a minority. This is a sampling preference, not a workload or angle-gap change.'
def assess(inputs,points,regions,bounds):
 records=[];w,h=bounds
 for a in inputs['angles']:
  v=a['vertex_id'];x,y=points[v];onx=abs(x)<1e-8 or abs(x-w)<1e-8;ony=abs(y)<1e-8 or abs(y-h)<1e-8
  boundary=regions[a['region']];j=boundary.index(v);adj=[points[boundary[(j+d)%len(boundary)]] for d in [-1,1]]
  oblique=any(abs(px-x)>1e-8 and abs(py-y)>1e-8 for px,py in adj)
  records.append({'vertex_id':v,'region':a['region'],'location':'frame_corner' if onx and ony else 'frame_edge' if onx or ony else 'interior','oblique_incident_edge':oblique})
 n=len(records);corners=sum(r['location']=='frame_corner' for r in records);interior=sum(r['location']=='interior' for r in records)
 return {'angle_location_records':records,'frame_corner_angle_count':corners,'interior_angle_count':interior,'oblique_angle_count':sum(r['oblique_incident_edge'] for r in records),'angle_location_preferred':corners==0 and interior*2>=n and any(r['oblique_incident_edge'] for r in records)}
