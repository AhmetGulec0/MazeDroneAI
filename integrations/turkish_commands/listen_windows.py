"""Capture one Turkish Vosk utterance on the Windows host."""
import array
import json
from pathlib import Path
import sys

BINARY_VOICE = Path(__file__).resolve().parents[3] / 'BinaryLED-AI' / 'voice'
sys.path.insert(0,str(BINARY_VOICE))
from capture_native import choose_realtek, pcm16, resample, stats
import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel

COMMAND_GRAMMAR = (
    'kalkış yap', 'labirenti çöz', 'göreve başla', 'havada bekle', 'göreve devam et',
    'görevi durdur', 'iniş yap', 'iniş yapma', 'inme', 'kalkış yapma', '[unk]',
)
MODEL_DIR = BINARY_VOICE / 'vosk-model-small-tr-0.3'
MIN_CONFIDENCE = .85


def confidence(result):
    return min((word.get('conf',0) for word in result.get('result',[])), default=0)


def decode_commands(model, pcm):
    def decode(grammar=None):
        decoder = (KaldiRecognizer(model, 16000, json.dumps(grammar,ensure_ascii=False))
                   if grammar is not None else KaldiRecognizer(model, 16000))
        decoder.SetWords(True)
        decoder.AcceptWaveform(pcm)
        return json.loads(decoder.FinalResult())

    graph = MODEL_DIR / 'graph'
    dynamic = any((folder/'HCLr.fst').is_file() and (folder/'Gr.fst').is_file()
                  for folder in (MODEL_DIR, graph))
    missing = sorted({word for phrase in COMMAND_GRAMMAR for word in phrase.split()
                      if model.vosk_model_find_word(word) < 0})
    grammar = [phrase for phrase in COMMAND_GRAMMAR if not set(phrase.split()).intersection(missing)]
    free = decode()
    info = dict(grammar_active=dynamic and '[unk]' in grammar, grammar_excluded_words=missing)
    if not info['grammar_active']:
        return {**free, **info}

    restricted = decode(grammar)
    restricted_text, free_text = restricted.get('text',''), free.get('text','')
    if (free_text in COMMAND_GRAMMAR and free_text not in grammar
            and (restricted_text not in grammar or restricted_text == '[unk]')):
        return {**free, **info}
    # Do not discard an unknown token, a negation, or a confident conflicting
    # free transcription to turn it into an actionable candidate.
    conflict = (free_text != restricted_text and
                (confidence(free) >= MIN_CONFIDENCE or free_text in COMMAND_GRAMMAR))
    return {**restricted, **info, 'needs_review': conflict or restricted_text not in grammar}


def listen(cue=None):
    SetLogLevel(-1)
    model = Model(str(MODEL_DIR))
    device = choose_realtek()
    spec = sd.query_devices(device)
    rate = int(spec['default_samplerate'])
    channels = min(2, spec['max_input_channels'])
    if cue:
        cue()
    with sd.RawInputStream(device=device, samplerate=rate, channels=channels, dtype='float32') as stream:
        frames, overflowed = stream.read(rate*5)
    if overflowed:
        raise RuntimeError('Mikrofon akışı kesildi, yeniden deneyin.')
    # PortAudio returns a CFFI buffer. Copy its raw bytes, as in BinaryLED,
    # before interpreting them as interleaved float32 samples.
    try:
        raw = memoryview(frames).tobytes()
    except TypeError as exc:
        raise RuntimeError(f'Beklenmeyen mikrofon tamponu: {type(frames).__name__}.') from exc
    waveform = array.array('f')
    if waveform.itemsize != 4 or len(raw) != rate * 5 * channels * 4:
        raise RuntimeError('Mikrofon tamponu beklenen float32 çerçeve boyutunda değil.')
    waveform.frombytes(raw)
    tracks = [waveform[c::channels] for c in range(channels)]
    mono = max(tracks,key=lambda track:stats(track)['rms'])
    data = resample(mono,rate)
    level = stats(data)
    if level['rms'] < .001 or level['clipping_samples']:
        raise RuntimeError('Mikrofon seviyesi güvenilir bir çözüm için uygun değil.')
    if level['rms'] < .02:
        gain = max(1,min(4,.05/level['rms'],.9/level['peak']))
        data = array.array('f',(v*gain for v in data))
    pcm = pcm16(data)
    if len(pcm) != 5 * 16000 * 2:
        raise RuntimeError('Vosk için 16 kHz mono PCM16 tampon boyutu geçersiz.')
    return decode_commands(model, pcm)


if __name__ == '__main__':
    import winsound

    try:
        print(json.dumps(listen(lambda: winsound.Beep(880,180))))
    except Exception as exc:
        print(json.dumps(dict(error=str(exc))))
