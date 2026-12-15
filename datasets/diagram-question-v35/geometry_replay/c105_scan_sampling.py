"""First-longer-edge scan preferences, with rare full-scan None trials."""
POLICY='Keep about 10% None where feasible. For nonempty answers, prefer answer-edge/start-edge length ratios no greater than 2.0 and at least two further boundary edges after the answer before returning to the start. These are soft sampling preferences; None necessarily checks the full remaining boundary. All actual comparisons retain the 1.2 ratio minimum.'
def assess(values):
 first=next((i for i in range(1,len(values)) if values[i]>values[0]+1e-9),None)
 checked=values[1:first+1] if first is not None else values[1:]
 ratios=[max(values[0],x)/min(values[0],x) for x in checked] if values and min(values)>0 else []
 answer_ratio=values[first]/values[0] if first is not None else None
 remaining=len(values)-first-1 if first is not None else 0
 return {'scan_ratio_acceptable':bool(ratios) and min(ratios)>=1.2-1e-9,'comparison_count':first if first is not None else len(values)-1,'answer_start_length_ratio':answer_ratio,'untraversed_edges_after_answer':remaining,'scan_layout_preferred':first is None or answer_ratio<=2.0 and remaining>=2}
