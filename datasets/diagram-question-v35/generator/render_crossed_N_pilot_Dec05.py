"""Small native images, one visible region-count page, explicit crossed coverage."""
import html,json,collections
from pathlib import Path
from participant_wording_Dec03 import format_question
from display_variable_labels import format_variables
from question_combination_labels import combination_text
from generate_five_region_HK_dataset_Nov27 import answer_format

def render(out,specs,rows,items,summary):
 e=html.escape;types=list(dict.fromkeys(r['condition_id'] for r in rows));ns=[8,14,20]
 statuses={'infeasible_under_retained_filters':'Infeasible under retained filters','paired':'Complete pair','complex_partner_not_found':'Simple only — complex not found','no_valid_candidate_in_budget':'Not found in bounded search'}
 def anchor(r):return f"N{r['N']}-{r['condition_id']}-{r['local_level']}"
 def level_value(r):return '/'.join(str(v) for v in (r['property_level'],r['feature_level']) if v is not None)
 parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Crossed N pilot — Dec 5</title><style>
 body{font:16px/1.5 system-ui;color:#20384a;max-width:1100px;margin:auto;padding:18px}h1{font-size:27px}h2{margin-top:30px}h3{font-size:19px}.controls{position:sticky;top:0;z-index:5;background:#fff;padding:12px 0;border-bottom:2px solid #ccd;display:flex;gap:10px;align-items:center;flex-wrap:wrap}button,select{font:inherit;padding:7px 13px;border:1px solid #aabcca;border-radius:6px;background:#fff;cursor:pointer}button[aria-selected=true]{background:#205f87;color:white}button:focus-visible,a:focus-visible{outline:3px solid #e5aa36}.n-page[hidden]{display:none}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}article{padding:14px;border:1px solid #ccd;border-radius:5px}img{display:block;width:100%;max-width:320px;margin:12px auto}section.question{border-top:2px solid #aabcca;margin-top:32px;scroll-margin-top:85px}.local{margin:20px 0 32px;scroll-margin-top:85px}.missing{background:#fff6e5;border:2px dashed #c39642}.stats{font-size:14px;color:#526779}.badge{background:#e7f2e9;padding:3px 8px;border-radius:4px}.warning{background:#fff2db;padding:9px}.status{font-size:14px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd;padding:7px;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer}.explanation{max-width:850px}@media(max-width:650px){.pair{grid-template-columns:1fr}.controls{position:static}}
 </style><h1>Crossed region-count pilot</h1><div class="explanation"><p><b>20 question types × 3 local levels × N = 8, 14, 20 × simple/complex.</b> N = number of regions in the diagram.</p><p>Within each pair, question type, local workload and N are fixed. Simple and complex are provisional structural labels. Bounds, geometry filters and label-readability rules are unchanged.</p>''']
 parts.append('<p><b>'+str(len(items))+' examples · '+str(summary['complete_pairs'])+' complete pairs out of 180 settings.</b> One pair per setting; answer balance is not guaranteed at this pilot sample size.</p></div>')
 parts.append('<div class="controls" role="tablist" aria-label="Region count">')
 for n in ns:parts.append(f'<button type="button" role="tab" id="tab-{n}" aria-controls="page-{n}" aria-selected="false" data-n="{n}">N = {n}</button>')
 parts.append('<label for="jump">Question type:</label><select id="jump"><option value="">Jump to a question type</option>'+''.join('<option value="'+cid+'">'+cid+'</option>' for cid in types)+'</select></div>')
 for n in ns:
  rs=[r for r in rows if r['N']==n];xs=[x for x in items if x['region_count']==n];counts=collections.Counter(r['status'] for r in rs)
  parts.append(f'<div class="n-page" id="page-{n}" role="tabpanel" aria-labelledby="tab-{n}" hidden><h2>N = {n} regions</h2><p>{counts["paired"]}/60 complete pairs · {counts["complex_partner_not_found"]} simple-only settings · {counts["no_valid_candidate_in_budget"]} not-found settings · {counts["infeasible_under_retained_filters"]} infeasible settings · {len(xs)} examples.</p><table><thead><tr><th>Question type</th><th>Local: lower</th><th>Local: middle</th><th>Local: upper</th></tr></thead><tbody>')
  for cid in types:
   parts.append('<tr><th>'+cid+'</th>')
   for r in [r for r in rs if r['condition_id']==cid]:parts.append('<td><a href="#'+anchor(r)+'">'+e(level_value(r))+' · '+e(statuses[r['status']])+'</a></td>')
   parts.append('</tr>')
  parts.append('</tbody></table>')
  for cid in types:
   parts.append('<section class="question" id="N'+str(n)+'-'+cid+'"><h2>'+cid+'</h2><p><b>Combination:</b> '+e(combination_text(specs[cid]))+'</p>')
   for r in [r for r in rs if r['condition_id']==cid]:
    p,f=r['property_level'],r['feature_level'];workload='; '.join(str(specs[cid][label])+' = '+str(v) for label,v in [('H',p),('J',f)] if v is not None)
    parts.append('<div class="local" id="'+anchor(r)+'"><h3>Local '+r['local_level']+' · '+e(level_value(r))+'</h3><p>'+e(workload)+'</p><p class="status">'+e(statuses[r['status']])+' · '+str(r['candidate_count'])+' valid candidates in pool · '+str(r.get('attempts',0))+' fresh attempts.</p><div class="pair">')
    for tier in ['simple','complex']:
     x=next((x for x in xs if (x['condition_id'],x['property_level'],x['feature_level'],x['pilot_structure'])==(cid,p,f,tier)),None)
     if x is None:
      parts.append('<article class="missing"><h3>'+tier.capitalize()+'</h3><p><b>'+('Infeasible under retained filters.' if r.get('infeasible_reason') else 'Not found within this bounded search.')+'</b></p><p>'+ (r.get('infeasible_reason') or ('No valid candidate at this local level and N.' if not r['candidate_count'] else 'No structurally distinct partner found for the simplest valid candidate.'))+'</p><p>'+('Bounds and filters are retained.' if r.get('infeasible_reason') else 'Bounds and filters were not relaxed. This does not establish impossibility.')+'</p></article>');continue
     m=x['layout_metadata'];parts.append('<article><h3>'+tier.capitalize()+'</h3><p class="stats">'+str(n)+' regions · '+str(m['internal_vertices'])+' internal vertices · '+str(m['internal_bends'])+' internal bends<br>'+e(m['family'].replace('_',' '))+'</p><p>'+e(format_variables(format_question(x['question'])))+'</p><img loading="lazy" alt="'+cid+' '+r['local_level']+' '+tier+' diagram" src="'+e(x['diagram_path'])+'"><p><b>Answer format:</b> '+e(format_variables(answer_format(cid,x)))+'</p><details><summary>Correct answer</summary><p>'+e(format_variables(x['answer']))+'</p></details></article>')
    parts.append('</div><details><summary>Generation details</summary><pre>'+e(json.dumps(r['errors'],indent=2))+'</pre></details></div>')
   parts.append('</section>')
  parts.append('</div>')
 parts.append('<details><summary>Generation report and provisional selection rule</summary><p>For each fixed type/local/N, simple minimizes internal vertices, then internal bends, then concave corners among candidates found. Complex has no fewer internal vertices or internal bends, with a strict increase in at least one; pairs whose only difference is at most one additional internal vertex and no additional bends are excluded. The largest remaining candidate is selected. Existing pairs with adequate contrast are preserved. For the 28 pairs flagged as marginal in review, replacement complex candidates must add at least two internal bends; otherwise the complex slot remains pending. These labels are provisional. Exact answers and target labels may differ within a pair.</p><pre>'+e(json.dumps({k:v for k,v in summary.items() if k!='answers_by_type'},indent=2))+'</pre></details><details><summary>Actual answer distributions</summary><pre>'+e(json.dumps(summary['answers_by_type'],indent=2))+'</pre></details>')
 parts.append('''<script>
 let activeN=8;function showN(n){activeN=Number(n);document.querySelectorAll('.n-page').forEach(p=>p.hidden=p.id!=='page-'+activeN);document.querySelectorAll('[data-n]').forEach(b=>b.setAttribute('aria-selected',String(Number(b.dataset.n)===activeN)));}
 function revealHash(){const m=location.hash.match(/^#N(8|14|20)(?:-|$)/);if(m){showN(m[1]);const el=document.getElementById(location.hash.slice(1));if(el)requestAnimationFrame(()=>el.scrollIntoView());}else showN(activeN);}
 document.querySelectorAll('[data-n]').forEach(b=>b.addEventListener('click',()=>{showN(b.dataset.n);const cid=document.getElementById('jump').value;location.hash='N'+activeN+(cid?'-'+cid:'');if(!cid)window.scrollTo(0,0);}));
 document.getElementById('jump').addEventListener('change',e=>{if(e.target.value)location.hash='N'+activeN+'-'+e.target.value;});window.addEventListener('hashchange',revealHash);revealHash();
 </script></html>''')
 (out/'review.html').write_text(''.join(parts))
