"""TR-Dron-Ek parser and a closed MazeDrone operator-command vocabulary."""
import ctypes as C
from functools import lru_cache
import math
from pathlib import Path
import re
import subprocess
import sys
import threading
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
VENDOR = ROOT / 'vendor/tr-dron-ek'
sys.path.insert(0, str(VENDOR / 'src'))
from trdronek.model.features import sozcuk_ozellikleri, sonek_kodla
from trdronek.model.metin import cumle_on_belirtecleri, harf_mi, kucuk
from trdronek.sema import EYLEMLER, NEDENLER
from trdronek.taban.kural_v3 import KuralV3

LABELS = list(EYLEMLER) + ['REDDET:' + x for x in NEDENLER]
PHRASES = {
    'kalkış yap': ('takeoff', 'kalk', 'KALK'),
    'havada bekle': ('hold', 'bekle', 'BEKLE'),
    'göreve devam et': ('resume', 'devam et', 'DEVAM'),
    'iniş yap': ('land', 'in', 'IN'),
}
TASKS = {'labirenti çöz': 'solve', 'göreve başla': 'solve', 'görevi durdur': 'stop'}
MODEL_LOCK = threading.Lock()


@lru_cache(maxsize=1)
def engine():
    here = Path(__file__).parent
    mcu = VENDOR / 'mcu'
    sources = [here/'engine.c', mcu/'trdronek_mcu.c', mcu/'trdronek_mcu.h']
    lib = ROOT/'logs/trdronek-ek2.so'
    if not lib.exists() or any(p.stat().st_mtime_ns > lib.stat().st_mtime_ns for p in sources):
        tmp = lib.with_suffix('.tmp')
        subprocess.run(['gcc','-std=c99','-O2','-fPIC','-shared','-I',str(mcu),str(sources[0]),
                        str(sources[1]),'-lm','-o',str(tmp)], check=True, capture_output=True, timeout=20)
        tmp.replace(lib)
    dll = C.CDLL(str(lib))
    weights = C.create_string_buffer((VENDOR/'calisma/tur4/mcu/v4_ek2_t0.tdk').read_bytes())
    dll.load_ek2.argtypes = [C.c_void_p, C.c_size_t]
    dll.token_ek2.argtypes = [C.c_char_p,C.c_int,C.POINTER(C.c_int32),C.c_int]
    dll.infer_ek2.argtypes = [C.c_int,C.c_int,C.POINTER(C.c_int32),C.POINTER(C.c_int32),
                              C.POINTER(C.c_float),C.POINTER(C.c_uint8),C.POINTER(C.c_float)]
    if dll.load_ek2(weights, C.sizeof(weights)-1):
        raise RuntimeError('Model-v4 Ek2 ağırlıkları yüklenemedi.')
    return dll, weights


def inference(text):
    with MODEL_LOCK:
        dll, _weights = engine()
        words = text.split()
        if not 1 <= len(words) <= 48:
            raise ValueError('Komut uzunluğu geçersiz.')
        tokens, positions = cumle_on_belirtecleri(words)
        ids, mapping = [2], [-1]
        for token, idx in zip(tokens, positions):
            storage = (C.c_int32 * 62)()
            count = dll.token_ek2(token.encode(), harf_mi(token), storage, 63-len(ids))
            if count < 1 or len(ids)+count >= 64:
                raise ValueError('Komut model bağlamına sığmıyor.')
            ids.extend(storage[:count])
            mapping.extend([idx] * count)
        ids.append(3)
        mapping.append(-1)
        features = sozcuk_ozellikleri(words, None)
        suffixes = [sonek_kodla(word) for word in words]
        flags = [v for i in mapping for v in (features[i] if i >= 0 else [0]*8)]
        chars = [v for i in mapping for v in (suffixes[i] if i >= 0 else [0]*6)]
        out = (C.c_float * 55)()
        if dll.infer_ek2(len(ids),len(words),(C.c_int32*len(ids))(*ids),
                         (C.c_int32*len(ids))(*mapping),(C.c_float*len(flags))(*flags),
                         (C.c_uint8*len(chars))(*chars),out):
            raise RuntimeError('C99 komut çıkarımı başarısız.')
        index = max(range(21), key=lambda i: out[i])
        confidence = 1/sum(math.exp((v-out[index])/max(out[53], .01)) for v in out[:21])
        single = all(max(range(16), key=lambda i: out[base+i]) == 15 for base in (21,37))
        return dict(action=LABELS[index], confidence=round(confidence,6), threshold=out[54], single=single)


def resolve(text):
    normalized = ' '.join(kucuk(unicodedata.normalize('NFC',text)).split())
    if not normalized or len(normalized) > 120:
        return dict(action=None, source='ret')
    normalized = re.sub(r'[.!]$', '', normalized)
    if normalized in TASKS:
        return dict(action=TASKS[normalized], source='MazeDrone görev katmanı')
    entry = PHRASES.get(normalized)
    canonical = entry[1] if entry else normalized
    rule, metadata = KuralV3([]).coz_ayrintili(canonical)
    model = inference(canonical)
    action, source = None, 'ret'
    if entry and not metadata.get('guvenlik_kilidi'):
        steps = rule.get('adimlar',[])
        if rule['tip'] == 'plan' and [s['eylem'] for s in steps] == [entry[2]]:
            action, source = entry[0], 'Melez-v3 / Kural-v3'
        elif rule['tip'] == 'reddet' and model['single'] and model['action'] == entry[2] and model['confidence'] >= model['threshold']:
            action, source = entry[0], 'Melez-v3 / Model-v4 Ek2'
    return dict(action=action, source=source, model=model, rule=rule)
