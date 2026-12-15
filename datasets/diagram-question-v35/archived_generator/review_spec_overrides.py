"""Explicit review decisions after the workbook; retain original cells for provenance."""
def _apply_original_review_override(cid,row):
 if cid in {'C-102','C-123','C-119'}:
  row=dict(row);row['L']=row.get('L','').split(' Review Dec 3:')[0]
 if cid=='C-035':
  row=dict(row);row.update(G='Let v₁ be [start vertex locator]. Let v₂ be [end vertex locator]. Starting at v₁, take the edge of region {target_region}’s boundary that leads to the {initial_direction}, then follow the boundary until you reach v₂. Stop there. For each edge you traverse, indicate whether you move to the left or to the right.',_review_wording_override='User Dec 3: clarify first edge and stopping at v2; preserve sampled Left/Right, filters and bounds.')
  return row
 if cid=='C-032':
  row=dict(row);row['_review_wording_override']='Two vertices: higher; three or more: highest. Filters and numeric bounds unchanged.'
  for col in ('F','G'):row[col]=row.get(col,'').replace('Which vertex has the highest overall position in the diagram?','Which of these vertices is highest in the diagram?')
  return row
 if cid=='C-056':
  row=dict(row);row.update(G='Let v₁ be {start vertex locator}. Starting at v₁, trace the boundary of region {target_region} {direction} until you return to v₁. List, in order, every region touched, including point contacts, starting with region {starting_region}. Ignore point-only contacts at v₁. Treat outside the frame as “Outside”. List a region again if encountered again later.',_review_wording_override='User Dec 3: start with the neighbor across the first traversed edge; ignore point-only contacts at v1 and stop on first return. Name the first encounter explicitly; numeric bounds unchanged.')
  return row
 if cid=='C-092':
  row=dict(row);row.update(G='Let e₁ be the edge of A that meets region B [unique shared-edge locator]. Extend e₁ in both directions to form line L₁. Let v₁ be [vertex description]. Let v₂ be [vertex description]. … How many of these vertices lie on L₁?',_review_wording_override='User Dec 3: separate edge/line definition, named vertex definitions and count question; no extra diagram annotations. Filters and H–K bounds unchanged.')
  return row
 if cid=='C-100':
  row=dict(row)
  for col in ('F','G'):
   row[col]=row.get(col,'').replace('only at a single vertex','only at a single point').replace('shared vertex','shared point')
  row['_review_wording_override']='User Dec 3: shared point wording; contact geometry, filters and bounds unchanged.'
  return row
 if cid=='C-043':
  row=dict(row);row.update(G='Identify specified edges and extend them to partition the target region. Which piece has the largest area? With one line, answer Left/Right or Above/Below according to its slope; with multiple lines, list the lines that form sides of the largest piece.',_review_wording_override='User Dec 2: slope-appropriate single-line side labels or unique multi-line boundary sets. H–K workload bounds unchanged.')
  return row
 if cid=='C-036':
  row=dict(row);row.update(F='Let e₁ be [edge locator]. Extend e₁ in both directions to form L₁. Which regions’ interiors does L₁ pass through? List each region only once. Boundary-only contact does not count.',G='Let e₁, …, eₙ be [edge locators]. Extend them in both directions to form lines L₁, …, Lₙ. Which regions’ interiors does at least one of these lines pass through? List each region only once. Boundary-only contact does not count.',_review_wording_override='User Dec 2: return one combined distinct-region set across all extended lines. Preserve original Edge × Extension labels and H–K bounds.')
  return row
 if cid in {'C-119','C-123'}:
  row=dict(row)
  row.update(L=row.get('L','')+' Review Dec 3: count ordered encounters including Outside and repeated encounters for C119; for C123 count both neighbor sets after excluding targets, counting shared members in each set. Odd set-size sums permit only No.',H=('Neighbor encounters placed in boundary order' if cid=='C-119' else 'Sum of the two neighbor-set sizes, excluding the targets'),_review_workload_override='User Dec 3: count ordered neighbor encounters for C119 and sum both neighbor sets for C102/C123; retain numeric H–K bounds.')
  return row
 if cid=='C-102':
  from c102_neighbor_set_wording import question
  row=dict(row);row.update(H='Sum of the two vertex-only neighbor-set sizes, excluding the targets',L=row.get('L','')+' Review Dec 3: count both neighbor sets after excluding targets; shared neighbors count in each set. Preserve the nonempty-set and No-overlap preferences. Odd sums allow only No; balance Yes/No at feasible even levels.',F=question('A','B'),G=question('{region_a}','{region_b}'),_review_wording_override='User Dec 2: two-sentence plain-language comparison of neighbor sets; unchanged geometry, labels and H–K bounds.')
  return row
 if cid=='C-058':
  row=dict(row)
  if '_original_HK' not in row:row['_original_HK']={c:row.get(c,'') for c in 'HIJK'}
  row.update(H='Touching neighbors ordered by centroid height',I='2–4',J='—',K='—',F='Let the center of a region be its area centroid. Order the regions that touch region F, including at a single point, from top to bottom by their centers.',G='Let the center of a region be its area centroid. Order the regions that touch region {target_region}, including at a single point, from top to bottom by their centers.',L='Local complexity counts neighbors ordered; include point contacts, exclude target and Outside, and require a non-neighbor. Centroid-height gap >=5%, prefer >=8%. No union and no separate union-edge dimension.',O='',_review_override='User Dec 2: C058 orders touching neighbors by centroid height. Preserve numeric range 2–4, retire obsolete union-edge feature dimension; source workbook unchanged.')
  return row
 if cid!='C-098':return row
 row=dict(row)
 if '_original_HK' not in row:row['_original_HK']={c:row.get(c,'') for c in 'HIJK'}
 row.update(H='Vertex-only neighbors placed in boundary encounter order',I='2–4',J='—',K='—',G='Let v₁ be {start vertex locator}, a vertex on the boundary of region {target_region}. Starting at v₁, trace the boundary of region {target_region} counterclockwise until you return to v₁. List, in order, the regions that touch region {target_region} only at a single vertex and share no edge with it. Only include labeled regions inside the frame; exclude Outside.',L='One boundary walk. Local complexity is the number of vertex-only neighbors to order (2–4); different neighbors may share a contact point. At that point, order exterior regions from the arrival edge to the departure edge in the traversal direction. Each neighbor still has exactly one contact point.',_review_override='User review: ordered vertex-only neighbor count, 2–4; replaces original boundary-vertex workload. Workbook file retained unchanged.')
 return row

# Explicit adopted Dec 3 bounds and wording decisions override the workbook.
def apply_review_override(cid,row):
 import json
 from pathlib import Path
 result=_apply_original_review_override(cid,row)
 decisions=json.loads(Path(__file__).with_name('local_review_decisions_Dec03.json').read_text())
 if cid in decisions:
  result=dict(result);result.update(decisions[cid])
 return result
