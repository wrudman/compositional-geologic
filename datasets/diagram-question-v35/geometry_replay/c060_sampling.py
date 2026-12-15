"""Soft count-spread preference and answer-position quotas for C060."""
PREFERENCE_TEXT='Prefer candidate groups with smaller neighbor-count differences, especially a close first/second comparison. This is a sampling preference: retain unique maxima and unchanged mean/count bounds. Balance the correct answer’s listed position within each local × global condition in formal batches.'

def spread_score(counts):
 values=sorted(counts,reverse=True)
 return values[0]-values[-1],values[0]-values[1]

def position_candidates(group,winner,position,rng):
 others=[f for f in group if f!=winner];rng.shuffle(others)
 if not 0<=position<=len(others):raise ValueError('Answer position outside candidate list')
 others.insert(position,winner)
 return others

class AnswerPositionQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng,candidate_count):
  counts=self.counts.setdefault(key,[0]*candidate_count)
  if len(counts)!=candidate_count:raise ValueError('Inconsistent candidate count within condition')
  least=min(counts);return rng.choice([i for i,n in enumerate(counts) if n==least])
 def record_selected(self,key,item):
  candidates=item['question_inputs']['candidate_regions'];position=candidates.index(item['answer'])
  counts=self.counts.setdefault(key,[0]*len(candidates));counts[position]+=1
  return position
