"""Name the first encounter explicitly, after traversal direction is selected."""
import re
POLICY='C-056 starts across the first traversed edge, includes the remaining start-vertex point contacts at the end of the walk. It explicitly names the first region in the encounter sequence. Keep point contacts and repeated encounters, including a repeat near the return to the starting vertex.'
def apply(question,sequence):
 if not sequence:raise ValueError('C056 requires a nonempty encounter sequence')
 first=sequence[0];anchor='Outside' if first=='Outside' else 'region '+first
 text='List, in order, every region touched, including point contacts, starting with '+anchor+'.'
 pattern=r'(?:Start (?:the list )?with (?:region [A-Z]|Outside)\. )?List, in order, every region touched, including point contacts(?:, starting with (?:region [A-Z]|Outside))?\.'
 if not re.search(pattern,question):raise ValueError('Unrecognized C056 encounter instruction')
 question=re.sub(pattern,lambda m:text,question,count=1)
 question=re.sub(r'\s*Ignore point-only contacts at v[1₁]\.', '', question)
 return question
