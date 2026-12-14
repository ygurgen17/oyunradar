"""Oyun başlığı normalizasyonu (mağazalar arası eşleştirme için).

Amaç aynı oyunun farklı mağazalardaki yazımlarını aynı anahtara indirmektir:
``"The Witcher® 3: Wild Hunt"`` ve ``"The Witcher 3 - Wild Hunt"`` → ``"the witcher 3 wild hunt"``.

Sürüm ekleri (GOTY, Deluxe vb.) bilinçli olarak SİLİNMEZ: sürümler ve DLC'ler
ana oyunla birleştirilmez, ayrım ürün türüyle yapılır.
"""

from __future__ import annotations

import re
import unicodedata

_TRADEMARKS = re.compile(r"[™®©℠]")
# Kesme işaretleri kelimeyi bölmez: "Assassin's" → "assassins".
_APOSTROPHES = re.compile(r"['’`´]")
_NON_ALNUM = re.compile(r"[^0-9a-z]+")

# "I" ve "X" bilinçli olarak dışarıda: "I Am Bread", "Mega Man X" gibi başlıkları bozar.
_ROMAN_TO_ARABIC: dict[str, str] = {
    "ii": "2",
    "iii": "3",
    "iv": "4",
    "v": "5",
    "vi": "6",
    "vii": "7",
    "viii": "8",
    "ix": "9",
    "xi": "11",
    "xii": "12",
    "xiii": "13",
    "xiv": "14",
    "xv": "15",
    "xvi": "16",
}

# Türkçe ve Latin harfler için ASCII karşılıkları (NFKD'nin çözmedikleri).
_SPECIAL_LETTERS = str.maketrans(
    {"ı": "i", "ß": "ss", "ø": "o", "æ": "ae", "œ": "oe", "đ": "d", "ł": "l"}
)


def normalize_title(title: str) -> str:
    """Başlığı eşleştirme anahtarına dönüştürür. Boş sonuç için ValueError."""
    text = _APOSTROPHES.sub("", _TRADEMARKS.sub("", title))
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().translate(_SPECIAL_LETTERS)
    text = text.replace("&", " and ")
    text = _NON_ALNUM.sub(" ", text)
    tokens = [_ROMAN_TO_ARABIC.get(token, token) for token in text.split()]
    result = " ".join(tokens)
    if not result:
        raise ValueError(f"Başlık normalize edilemedi: {title!r}")
    return result
