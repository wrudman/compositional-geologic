"""Keep named candidate vertices separate from the source edge definition."""
import re
POLICY='C-092 wording: define and extend the source edge, then define candidate vertices with Let v1 be … and ask how many lie on the line. Require a uniquely identified “the edge of A that meets region B” source locator; reject endpoint-based source locators. No extra diagram annotations.'
def rewrite(question,count):
 match=re.search(r'Consider the following (?:candidate )?vertices: (.*?)\. How many of these vertices lie on (L\d+)\?',question)
 if match:
  descriptions=match[1].split('; ');descriptions[-1]=re.sub(r'^and ','',descriptions[-1])
  if len(descriptions)!=int(count):return question
  text=' '.join(f'Let v{i+1} be {description}.' for i,description in enumerate(descriptions))+' How many of these vertices lie on '+match[2]+'?'
  question=question[:match.start()]+text+question[match.end():]
 return question.replace('form straight line','form line').replace('lie exactly on L','lie on L')
