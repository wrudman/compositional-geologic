"""Question types explicitly removed from the active study."""
RETIRED={'C-037':'User Dec 3: invalid Edge × Order combination per Jacob trial comment response; ordering by length introduces Size and overlaps C-107.'}

# Reversible holds: original invalid notes need a retention decision.
ON_HOLD={}
# User Dec 3 restored all seven provisional holds; C-037 remains retired.
EXCLUDED=set(RETIRED)|set(ON_HOLD)
