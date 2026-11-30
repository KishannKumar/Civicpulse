def relationship_score(semantic, geographic, temporal, compatibility):
    # Initial experimental baseline; not a trained classifier.
    values = (semantic, geographic, temporal, compatibility)
    if not all(0 <= v <= 1 for v in values):
        raise ValueError('All factors must be between 0 and 1')
    return sum(w*v for w,v in zip((.45,.30,.15,.10),values))

def find_related_complaints(new_complaint, candidates):
    raise NotImplementedError('Leader: implement candidate filtering and grouping')
