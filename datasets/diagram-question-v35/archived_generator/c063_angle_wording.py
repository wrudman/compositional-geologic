"""Flatten already uniquely resolved vertex locators into angle definitions."""
import re
POLICY='Define each angle directly at its uniquely identified vertex; no extra diagram annotations. Vertex locator uniqueness and existing readability checks are retained.'
def merge_definitions(question):
 vertices=dict(re.findall(r'Let (v\d+) be ([^.]+)\.',question))
 if not vertices:return question
 used=set()
 def replace(m):
  angle,region,vertex=m.groups()
  if vertex not in vertices:raise ValueError('Missing vertex locator for '+angle)
  used.add(vertex)
  return f'Let {angle} be the interior angle of region {region} at {vertices[vertex]}.'
 result=re.sub(r'Let (a\d+) be the interior angle of region ([A-Z]) at (v\d+)\.',replace,question)
 if used!=set(vertices):raise ValueError('Do not discard unconsumed vertex definitions')
 result=re.sub(r'Let v\d+ be [^.]+\.\s*','',result)
 if re.search(r'\bv\d+\b',result):raise ValueError('Unresolved vertex reference')
 return result
