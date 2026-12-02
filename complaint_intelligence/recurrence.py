"""Public Problem Comeback Detector interface; preserves the starter signature."""
from functools import lru_cache
from .comeback_detector.detector import ComebackDetector

@lru_cache(maxsize=1)
def load_detector():
    return ComebackDetector()

def detect_recurrence(new_complaint, resolved_incidents):
    return load_detector().detect(new_complaint, resolved_incidents)
