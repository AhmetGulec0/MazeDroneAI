"""Serialization only. No teacher/action selection; no geometry or target input."""
from src.navigation.protocol import features
VERSION='phase4-edge-marks-parent-allowed-v4'
def serialize(f):
    # Trémaux labels depend on observed exits, edge marks, parent and admissibility.
    # History/loop flags are correlated distractions; omit them in train AND runtime.
    return 'e'+f['e']+' v'+f['v']+' p'+f['p']+' a'+f['a']+' ='
def encode(observation):return serialize(features(observation))
