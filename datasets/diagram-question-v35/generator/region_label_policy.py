"""U is reserved for a constructed union, never an original region."""
import string
ALPHABET=string.ascii_uppercase.replace('U','')
def region_label(index):
 if index<0:raise ValueError('Region index must be nonnegative')
 label='';value=index+1
 while value:
  value,remainder=divmod(value-1,len(ALPHABET));label=ALPHABET[remainder]+label
 return label
