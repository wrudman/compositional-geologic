"""Explicit crossed local levels, independent of full integer bound ranges."""
import itertools
def pairs(row):
 p=row.get('_review_cross_property_levels',row.get('_review_cross_local_levels'))
 f=row.get('_review_cross_feature_levels',row.get('_review_cross_local_levels'))
 return list(itertools.product(p,f)) if p is not None and f is not None else None
