# MIT, Savas Takan (2026). Extracted text preprocessing from veri_v3.py, ag_v4.py and veri_v4.py.
import re
from .. import cozucu

def yer_bitleri(words, places):
    # MazeDrone commands have no named landing targets.
    if places:
        raise ValueError("No place vocabulary is used for these commands")
    return [0] * len(words)

_SAYI_SOZ = {
    "sifir", "bir", "iki", "uc", "dort", "dord", "bes", "alti", "yedi", "sekiz", "dokuz",
    "on", "yirmi", "otuz", "kirk", "elli", "altmis", "yetmis", "seksen", "doksan",
    "yuz", "bin", "bucuk", "yarim", "ceyrek",
}

_BIRIM_ONEK = ("metre", "santim", "kilometre", "derece", "saniye", "dakika", "saat",
               "kare", "poz", "tane", "adet", "tur")

_BIRIM_TAM = {"m", "mt", "cm", "km", "sn", "san", "dk", "m/s", "km/s", "km/sa"}

_SORU_PARCA = re.compile(r"^m[iu](?:s[iu]n(?:[iu]z)?|y[iu][mz])?$")

_YON_ONEK = ("ileri", "geri", "sol", "sag", "yukari", "asagi", "one", "arkaya",
             "kuzey", "guney", "dogu", "bati", "saat", "ters")

_OLUMSUZ_SOZ = {"degil", "degilsin", "degilsiniz", "asla", "sakin", "unut", "birak", "vazgec"}

_OLUMSUZ_EK = re.compile(
    r".{2,}(?:m[ae]|m[ae]y[iu]n(?:[iu]z)?|m[ae]z(?:s[iu]n(?:[iu]z)?)?|m[ae]m[ae]l[iu]|"
    r"m[ae]s[iu]n|m[ae]s[ae]n|m[ae]d[ae]n|m[ae]y[iu]nc[ae]|m[ae]y[iu]p|m[ae]y[ae]c[ae][kg]|"
    r"m[iu]yor|m[ae]m[ae][nk]|m[ae]m[ae]s[iu]|m[ae]m[ae]y[ae]|m[ae]d[iu]n?)$"
)

_OLUMSUZ_HARIC = {
    "tamam", "hemen", "zaman", "komutan", "komutanim", "hocam", "kaptan", "dostum",
    "ustadim", "kamera", "kamerayi", "kamerani", "metre", "metreye", "santimetre",
    "kilometre", "derece", "dereceye", "saniye", "dakika", "durum", "normal",
    "devam", "mesafe", "selam", "merhaba", "ama", "hemen", "simdi", "artik",
    "mumkunse", "zahmet", "olmazsa", "fena", "olmaz", "unutma",
}

def _temiz_katla(w: str) -> str:
    k = cozucu.katla(w).split("'")[0].split("’")[0]
    return re.sub(r"[^\w/]", "", k)

def sozcuk_ozellikleri(sozcukler: list[str], yerler, mod: str = "tam") -> list[list[float]]:
    """Her sözcük için yüzey özellik vektörü döndürür.

    mod:
      - 'yok': boş (0 boyut)
      - 'yer': yalnız yer_var (1 boyut; Tur 2 ablasyonuyla birebir aynı)
      - 'tam': 8 boyutlu yüzey biçimbilim ipuçları
    """
    if mod == "yok":
        return [[] for _ in sozcukler]
    yer_b = yer_bitleri(sozcukler, yerler)
    if mod == "yer":
        return [[float(b)] for b in yer_b]

    out = []
    for w, yb in zip(sozcukler, yer_b):
        k = _temiz_katla(w)
        # 1. sayı
        sayi = 1.0 if (bool(re.fullmatch(r"\d+(?:[.,]\d+)?[a-z]*", k)) or k in _SAYI_SOZ) else 0.0
        # 2. birim
        birim = 1.0 if (k in _BIRIM_TAM or any(k.startswith(b) for b in _BIRIM_ONEK)) else 0.0
        # 3. soru
        soru = 1.0 if ("?" in w or bool(_SORU_PARCA.fullmatch(k)) or re.search(r"m[iu]s[iu]n$", k)) else 0.0
        # 4. olumsuzluk adayı (yer adı, sayı ve birim dışındaki sözcüklerde)
        olumsuz = 0.0
        if not yb and not sayi and not birim and k not in _OLUMSUZ_HARIC:
            if k in _OLUMSUZ_SOZ or bool(_OLUMSUZ_EK.fullmatch(k)):
                olumsuz = 1.0
        # 5. yön
        yon = 1.0 if any(k.startswith(y) for y in _YON_ONEK) else 0.0
        # 6-7. yönelme ve ayrılma yüzeyi (yer adı veya ölçü biriminde)
        yon_ek = 0.0
        ayr_ek = 0.0
        if yb or birim or sayi:
            if re.search(r"(?:d[ae]n|t[ae]n)$", k):
                ayr_ek = 1.0
            elif k not in _BIRIM_TAM and not any(k == b for b in _BIRIM_ONEK) and k not in _SAYI_SOZ:
                if re.search(r"(?:y?[ae])$", k) and not re.search(r"(?:d[ae]|t[ae])$", k):
                    yon_ek = 1.0
            # Rakam kesmeli yönelme ("10'a", "90'a")
            if sayi and re.search(r"\d+(?:[.,]\d+)?'?y?[ae]$", cozucu.katla(w)):
                yon_ek = 1.0
        out.append([float(yb), sayi, birim, soru, olumsuz, yon, yon_ek, ayr_ek])
    return out

SONEK_UZUNLUK = 6

CHAR_ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz0123456789.,?!'-/"

CHAR_PAD = 0

CHAR_UNK = 1

CHAR_SOZLUK = {ch: i + 2 for i, ch in enumerate(CHAR_ALFABE)}

def sonek_kodla(sozcuk: str, uzunluk: int = SONEK_UZUNLUK) -> list[int]:
    """Sözcüğün noktalama arındırılmış son `uzunluk` karakterini sağa hizalı kodlar."""
    s = cozucu.kucuk(sozcuk).strip(".,;!?\"'() ")
    parca = s[-uzunluk:]
    ids = [CHAR_SOZLUK.get(ch, CHAR_UNK) for ch in parca]
    if len(ids) < uzunluk:
        ids = [CHAR_PAD] * (uzunluk - len(ids)) + ids
    return ids
