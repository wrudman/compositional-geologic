"""One distinct-region answer across all extended lines."""
def question_tail(line_count):
 if line_count==1:return 'Which regions’ interiors does L1 pass through? List each region only once. Boundary-only contact does not count.'
 return 'Which regions’ interiors does at least one of these lines pass through? List each region only once. Boundary-only contact does not count.'
def answer(crossed_regions):
 return ', '.join(sorted({name for sequence in crossed_regions for name in sequence})) or 'None'
POLICY='Combine the region-interior crossings of all specified lines into one set. List each region once, even if several lines pass through it; boundary-only contacts do not count. Local complexity remains the number of extended edges (1–3).'
