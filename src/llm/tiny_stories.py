"""Backward-compatible Phase 2 serializer and public Phase 3 real provider export."""
from src.llm.trained_provider import TinyStoriesProvider

def encode_observation(observation, open_threshold=4.85):
    def label(v):
        return 'UNKNOWN' if v is None else ('OPEN' if v>open_threshold else 'BLOCKED')
    return ' '.join(name+'='+label(observation.sectors[key]) for name,key in
                    [('FRONT','front_m'),('LEFT','left_m'),('RIGHT','right_m'),('BACK','back_m')])

