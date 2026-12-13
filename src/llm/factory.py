def make_provider(name):
    if name=='gemma':
        from src.llm.advanced import MemoryOllamaProvider
        return MemoryOllamaProvider()
    if name=='tinystories':
        from src.llm.trained_provider import TinyStoriesProvider
        return TinyStoriesProvider()
    if name=='classical':
        from src.navigation.classical import ClassicalProvider
        return ClassicalProvider()
    raise ValueError('Unknown model mode '+name+'; no implicit fallback')
