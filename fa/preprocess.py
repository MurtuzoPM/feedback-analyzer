"""Text cleaning, language detection and anonymisation.

All three steps are rule-based (classical AI): they are transparent,
fast, and work without any training data.
"""
from __future__ import annotations

import re
import unicodedata

# Letters that exist in Tajik Cyrillic but not in Russian.
TAJIK_LETTERS = set("ғӣқӯҳҷҒӢҚӮҲҶ")
# Very common short words, used when a text has no Tajik-only letters.
TAJIK_WORDS = {"ва", "аст", "дар", "бо", "ки", "мебошад", "нест", "хеле", "барои", "аз", "ин", "мекунад",
               "намекунад", "буд", "шуд", "лекин", "вале", "ман", "мо", "ба"}
RUSSIAN_WORDS = {"и", "не", "в", "на", "что", "это", "очень", "но", "как", "по", "с", "для", "все", "всё",
                 "есть", "нет", "был", "была", "было", "я", "мы", "он", "она", "к", "из", "за"}

_CYR = re.compile(r"[А-Яа-яЁёҒғӢӣҚқӮӯҲҳҶҷ]")
_LAT = re.compile(r"[A-Za-z]")
_WORD = re.compile(r"[A-Za-zА-Яа-яЁёҒғӢӣҚқӮӯҲҳҶҷ']+")
# Latin tokens that appear in Cyrillic comments and should not count as "English".
_LATIN_LOANS = {"moodle", "wi", "fi", "wifi", "pdf", "jupyter", "it", "pc", "ok", "youtube", "zoom", "excel"}


def clean_text(text: str) -> str:
    """Normalise unicode, remove control characters and squeeze whitespace."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text))
    text = "".join(ch for ch in text if unicodedata.category(ch)[0] != "C" or ch in "\n\t")
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def detect_language(text: str) -> str:
    """Return 'en', 'ru', 'tg', 'mixed' or 'unknown' using script and keyword rules."""
    words = _WORD.findall(text or "")
    if not words:
        return "unknown"
    cyr_words = [w for w in words if _CYR.search(w)]
    lat_words = [w for w in words if _LAT.search(w) and w.lower() not in _LATIN_LOANS]
    total = len(cyr_words) + len(lat_words)
    if total == 0:
        return "unknown"
    lat_share = len(lat_words) / total
    if lat_share >= 0.8:
        return "en"
    if 0.25 < lat_share < 0.8 and len(lat_words) >= 3 and len(cyr_words) >= 3:
        return "mixed"
    if any(ch in TAJIK_LETTERS for ch in text):
        return "tg"
    lower = [w.lower() for w in cyr_words]
    tg_hits = sum(w in TAJIK_WORDS for w in lower)
    ru_hits = sum(w in RUSSIAN_WORDS for w in lower)
    return "tg" if tg_hits > ru_hits else "ru"


# ----------------------------------------------------------------------------
# Anonymisation
# ----------------------------------------------------------------------------
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s\-()]{7,}\d)(?!\w)")
_STUDENT_ID = re.compile(r"\b\d{6,}\b")
_TITLE_EN = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|Miss|Prof|Professor|Teacher|Tutor)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?")
_TITLE_CYR = re.compile(
    r"(?i:\b(преподаватель|преподавательница|лектор|учитель|муаллим|омӯзгор|домулло|устод))\s+"
    r"[А-ЯЁҒӢҚӮҲҶ][а-яёғӣқӯҳҷ]+(?:\s+[А-ЯЁҒӢҚӮҲҶ][а-яёғӣқӯҳҷ]+)?"
)
# Capitalised Cyrillic words with a typical surname / patronymic ending, not at sentence start.
_SURNAME_CYR = re.compile(
    r"(?<=[^.!?\s]\s)[А-ЯЁҒӢҚӮҲҶ][а-яёғӣқӯҳҷ]{2,}(?:ова|ева|ов|ев|ина|зода|ович|овна|евич|евна|ён)\b"
)


def anonymise(text: str, extra_names: list[str] | None = None) -> tuple[str, int]:
    """Replace personal data with placeholders. Returns (text, number_of_replacements)."""
    count = 0

    def sub(pattern, repl, s):
        nonlocal count
        s, n = pattern.subn(repl, s)
        count += n
        return s

    text = sub(_EMAIL, "[EMAIL]", text)
    text = sub(_STUDENT_ID, "[ID]", text)   # before phones, so long digit runs become IDs
    text = sub(_PHONE, "[PHONE]", text)
    text = sub(_TITLE_EN, "[NAME]", text)
    text = sub(_TITLE_CYR, lambda m: f"{m.group(1)} [NAME]", text)
    text = sub(_SURNAME_CYR, "[NAME]", text)
    for name in extra_names or []:
        name = name.strip()
        if len(name) >= 3:
            text = sub(re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE), "[NAME]", text)
    return text, count
