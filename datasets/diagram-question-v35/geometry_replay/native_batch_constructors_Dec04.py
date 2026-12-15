"""Mix existing native random and directed contact constructors, never image edits."""
DEFAULT_MODES={'simple':['straight','protected','one_bend','two_bends'],'complex':['global_complex_early','global_complex','three_bends','one_bend','straight']}
def available_modes(tier,question_types,n,configured=None):
 modes=list(configured if configured is not None else DEFAULT_MODES[tier]);types=set(question_types)
 if configured is None and n>=12:
  if types&{'C-009','C-097','C-098','C-099'}:modes.append('contact_points')
  if 'C-100' in types:modes.append('contact_heights')
  if types&{'C-118','C-121'}:modes.append('contact_shared_edges')
 return modes

def build(seed,mode,n,tier):
 if mode=='contact_points':
  from constructive_C097_twelve_Dec04 import make_map
  return make_map(seed,n=n,neighbors=6,vertices=[4,8,12][seed%3])
 if mode=='contact_heights':
  from constructive_C100_six_Dec04 import make_map
  return make_map(seed,n=n,tier=tier,neighbors=6)
 if mode=='contact_shared_edges':
  from constructive_C121_six_Dec04 import make_map
  return make_map(seed,tier,n=n)
 from generate_five_region_HK_dataset_Nov27 import make_map
 return make_map(seed,mode,n)
