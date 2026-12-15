"""Touching-neighbor centroid-height ordering, adopted Dec 2."""
POLICY='Order all touching labeled neighbors by centroid height, top to bottom; point contacts count. Require at least one non-neighbor and adjacent centroid-height gaps >=5% diagram height; prefer >=8%. Prefer overlapping vertical extents and horizontal spread, rather than stacked horizontal strips. Prefer nonalphabetic answer order for 3+ neighbors; all permutations remain eligible. Local complexity is the number of neighbors ordered (2–6), with no union-edge dimension.'
def assess(names,centers,polygons,height=1):
 ordered=sorted(names,key=lambda n:centers[n][1],reverse=True);gaps=[centers[a][1]-centers[b][1] for a,b in zip(ordered,ordered[1:])]
 ranges={n:(min(y for x,y in polygons[n]),max(y for x,y in polygons[n])) for n in names}
 overlap=any(min(ranges[a][1],ranges[b][1])-max(ranges[a][0],ranges[b][0])>=.05*height for a,b in zip(ordered,ordered[1:]))
 strips=sum(max(x for x,y in polygons[n])-min(x for x,y in polygons[n])>=.75 and ranges[n][1]-ranges[n][0]<=.25*height for n in names)
 spread=max(centers[n][0] for n in names)-min(centers[n][0] for n in names)
 alphabetical=len(names)<3 or ordered not in (sorted(names),sorted(names,reverse=True))
 return {'centroid_order':ordered,'centroid_height_gaps':gaps,'centroid_height_acceptable':min(gaps)>=.05*height-1e-9,'centroid_height_preferred':min(gaps)>=.08*height-1e-9,'layout_preferred':overlap and strips<len(names) and spread>=.15,'answer_order_preferred':alphabetical,'centroid_horizontal_spread':spread}
