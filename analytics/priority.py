def priority_score(severity, safety, duration, frequency, recurrence, trend):
    # Experimental baseline, inputs 0 to 1. Aqil: define and evaluate factors.
    values = (severity, safety, duration, frequency, recurrence, trend)
    if not all(0 <= v <= 1 for v in values):
        raise ValueError('All factors must be between 0 and 1')
    return 100*sum(w*v for w,v in zip((.30,.25,.15,.15,.10,.05),values))
