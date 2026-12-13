"""Checkpoint selection uses held-out validation only."""
def select_validation(runs):
    if not runs:raise ValueError('No completed full training run')
    selected=max(runs,key=lambda r:(r['validation']['accuracy'],r['validation']['macro_f1'],-r['seed']))
    if selected['validation']['accuracy']<.9:raise ValueError('Validation below 90%; flight not enabled')
    return selected
