"""Türkçe metin ön işleme.

- Türkçeye uygun küçük harfe çevirme (I -> ı, İ -> i)
- Kişisel veri yer tutucuları, e-posta, bağlantı ve sayıların atılması
- Etkisiz kelime (stopword) temizliği
- Dört farklı kök bulma yöntemi: yok, Snowball, ilk-5-harf, Zeyrek (biçimbilimsel)
"""
from __future__ import annotations

import re
from functools import lru_cache

import snowballstemmer

STEMMERS = ("yok", "snowball", "ilk5", "zeyrek")

STOPWORDS = frozenset("""
acaba ama ancak artık aslında az bana bazı belki ben beni benim beri bile bir birkaç biri birşey biz
bize bizi bizim bu buna bunda bundan bunu bunun burada çok çünkü da daha dahi de defa değil diğer
diye dolayı en eğer gibi göre hala halde hangi hani hatta hem henüz hep hepsi her herhangi herkes
hiç için ile ilgili ise işte kadar karşın kendi kendine ki kim kimse mı mi mu mü nasıl ne neden
nerde nerede nereye niye niçin o olan olarak olduğu olduğunu olduğum olup olur olmak olması oysa
ona ondan onlar onu onun öyle pek rağmen sanki şayet şekilde siz size sizi sizin şey şimdi şöyle
şu şuna şunu tarafından tüm üzere var ve veya ya yani yapılan yapılması yaptığı yine yok zaten
""".split())

ASCII_FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")

_PLACEHOLDER = re.compile(r"\[[A-ZÇĞİÖŞÜ0-9 ._-]{2,30}\]")
_URL_EMAIL = re.compile(r"(https?://\S+|www\.\S+|\S+@\S+\.\S+)")
_APOSTROPHE = re.compile(r"(?<=\w)['’](\w+)")
_TOKEN = re.compile(r"[a-zçğıöşüâîû]+")


def turkish_lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower().replace("̇", "")


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    text = _PLACEHOLDER.sub(" ", text)
    text = _URL_EMAIL.sub(" ", text)
    text = turkish_lower(text)
    text = _APOSTROPHE.sub("", text)          # Erzurum'a -> erzurum
    tokens = [t for t in _TOKEN.findall(text) if len(t) > 1]
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return tokens


_snowball = snowballstemmer.stemmer("turkish")
_zeyrek = None


@lru_cache(maxsize=200_000)
def _stem_word(word: str, method: str) -> str:
    if method == "snowball":
        return _snowball.stemWord(word)
    if method == "ilk5":
        return word[:5]
    if method == "zeyrek":
        global _zeyrek
        if _zeyrek is None:
            import zeyrek

            _zeyrek = zeyrek.MorphAnalyzer()
        lemmas = _zeyrek.lemmatize(word)        # ör. "sınavına" -> ["sınav"]
        if not lemmas:
            return word
        # Birden çok aday varsa en kısa kökü (eşitlikte alfabetik ilkini) seç
        return turkish_lower(min(lemmas, key=lambda x: (len(x), x)))
    return word


class TurkishAnalyzer:
    """scikit-learn vektörleştiricilerine verilen çözümleyici (pickle edilebilir)."""

    def __init__(self, stemmer: str = "snowball", ngram_max: int = 2, fold_ascii: bool = False):
        if stemmer not in STEMMERS:
            raise ValueError(f"Bilinmeyen kök bulucu: {stemmer}")
        self.stemmer = stemmer
        self.ngram_max = ngram_max
        self.fold_ascii = fold_ascii

    def words(self, text: str) -> list[str]:
        words = [_stem_word(t, self.stemmer) for t in tokenize(text)]
        if self.fold_ascii:
            words = [w.translate(ASCII_FOLD) for w in words]
        return words

    def __call__(self, text: str) -> list[str]:
        words = self.words(text)
        grams = list(words)
        for n in range(2, self.ngram_max + 1):
            grams += [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]
        return grams


def char_preprocess(text: str) -> str:
    """Karakter n-gram özellikleri için: Türkçe küçült ve Türkçe karakterleri sadeleştir."""
    return " ".join(tokenize(text, remove_stopwords=False)).translate(ASCII_FOLD)
