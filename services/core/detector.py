import re
from typing import List, Dict, Optional

try:
    from services.core.ai_detector import detect_ai_spans, ai_available, AI_SUPPORTED  # type: ignore
except Exception:  # pragma: no cover
    def ai_available() -> bool:
        return False
    AI_SUPPORTED = set()  # type: ignore
    def detect_ai_spans(text: str, language: Optional[str] = None, wanted_entities: Optional[List[str]] = None) -> List[Dict]:
        return []

EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b")

OIB_FORMAT_RE = re.compile(r"\b\d{11}\b")

def is_valid_oib(oib: str) -> bool:
    if not OIB_FORMAT_RE.fullmatch(oib):
        return False
    digits = [int(d) for d in oib]
    control = digits[-1]
    val = 10
    for d in digits[:10]:
        val = (val + d) % 10
        if val == 0:
            val = 10
        val = (val * 2) % 11
    check = 11 - val
    if check == 10:
        check = 0
    return check == control

IBAN_CLEAN_RE = re.compile(r"[ \t]+")

IBAN_LENGTHS = {
    "HR": 21, "DE": 22, "IT": 27, "AT": 20, "SI": 19, "BA": 20,
}

IBAN_CANDIDATE_RE = re.compile(r"\b([A-Z]{2}\d{2}[A-Z0-9]{11,30})\b", re.IGNORECASE)

def iban_mod97_ok(iban: str) -> bool:
    s = IBAN_CLEAN_RE.sub("", iban).upper()
    if len(s) < 15 or len(s) > 34:
        return False
    s = s[4:] + s[:4]
    nums = ""
    for ch in s:
        if ch.isdigit():
            nums += ch
        elif "A" <= ch <= "Z":
            nums += str(ord(ch) - 55)
        else:
            return False
    rem = 0
    for c in nums:
        rem = (rem * 10 + int(c)) % 97
    return rem == 1

def is_valid_iban(iban: str, language: Optional[str] = None) -> bool:
    s = IBAN_CLEAN_RE.sub("", iban).upper()
    cc = s[:2]
    if cc in IBAN_LENGTHS and len(s) != IBAN_LENGTHS[cc]:
        return False
    return iban_mod97_ok(s)

# ---------------------------
# Kreditne kartice – Luhn + brend regex
# ---------------------------
CARD_PATTERNS = [
    ("VISA", re.compile(r"^4\d{12}(\d{3})?(\d{3})?$")),  # 13,16,19
    ("MASTERCARD", re.compile(r"^(5[1-5]\d{14}|2(2[2-9]\d{12}|[3-6]\d{13}|7[01]\d{12}|720\d{12}))$")),
    ("AMEX", re.compile(r"^3[47]\d{13}$")),
    ("DISCOVER", re.compile(r"^6(?:011|5\d{2})\d{12}$")),
    ("DINERS", re.compile(r"^3(?:0[0-5]|[68]\d)\d{11}$")),
    ("MAESTRO", re.compile(r"^(?:5[06789]\d{0,}|6\d{0,})\d{10,17}$")),
]

PAN_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")

def luhn_ok(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    total = 0
    parity = (len(digits) - 2) % 2
    for i, d in enumerate(digits[:-1]):
        if i % 2 == parity:
            d = d * 2
            if d > 9:
                d -= 9
        total += d
    check = (10 - (total % 10)) % 10
    return check == digits[-1]

def normalize_digits(s: str) -> str:
    return "".join(ch for ch in s if ch.isdigit())

def is_card_number(s: str) -> bool:
    digits = normalize_digits(s)
    if any(p.fullmatch(digits) for _, p in CARD_PATTERNS):
        return luhn_ok(digits)
    return luhn_ok(digits)

# ---------------------------
# Telefoni – generički E.164 + osnovni nacionalni uzorci
# ---------------------------
PHONE_E164_RE = re.compile(r"\b\+?[1-9]\d{7,14}\b")

PHONE_PATTERNS_BY_LANG = {
    "hr": [re.compile(r"\b(?:\+385|0)(?:1|9\d|2[1-3]|3[1-5]|4[0-2]|5[1-3])\d{6,7}\b")],
    "de": [re.compile(r"\b(?:\+49|0)\d{10,12}\b")],
    "it": [re.compile(r"\b(?:\+39|0)\d{8,11}\b")],
    "ba": [re.compile(r"\b(?:\+387|0)\d{8,9}\b")],
    "at": [re.compile(r"\b(?:\+43|0)\d{9,12}\b")],
    "si": [re.compile(r"\b(?:\+386|0)\d{7,9}\b")],
}

def detect_phones(text: str, language: Optional[str]) -> List[Dict]:
    spans: List[Dict] = []
    if language and language in PHONE_PATTERNS_BY_LANG:
        for pat in PHONE_PATTERNS_BY_LANG[language]:
            for m in pat.finditer(text):
                spans.append({"start": m.start(), "end": m.end(), "label": "PHONE", "value": m.group(0)})
    for m in PHONE_E164_RE.finditer(text):
        spans.append({"start": m.start(), "end": m.end(), "label": "PHONE", "value": m.group(0)})
    return spans

# ---------------------------
# Dedupe helper
# ---------------------------
def dedupe_overlaps(spans: List[Dict]) -> List[Dict]:
    spans_sorted = sorted(spans, key=lambda s: (-(s["end"] - s["start"]), s["start"]))
    kept: List[Dict] = []
    used = [False] * len(spans_sorted)
    for i, s in enumerate(spans_sorted):
        if used[i]:
            continue
        kept.append(s)
        for j in range(i + 1, len(spans_sorted)):
            if used[j]:
                continue
            t = spans_sorted[j]
            if not (t["end"] <= s["start"] or t["start"] >= s["end"]):
                used[j] = True
    return sorted(kept, key=lambda s: s["start"])

# ---------------------------
# Glavna funkcija detekcije (ensemble: regex + AI)
# ---------------------------
def detect_spans(
    text: str,
    entities: Optional[List[str]] = None,
    language: Optional[str] = None
) -> List[Dict]:
    """
    Vraća listu spanova: {"start": int, "end": int, "label": "...", "value": "..."}
    Regex: EMAIL, OIB, IBAN, CARD, PHONE
    AI (ako je dostupan): PERSON/ORGANIZATION/LOCATION/DATE_TIME/ADDRESS/...
    """
    want = set(entities) if entities else {"EMAIL", "OIB", "IBAN", "CARD", "PHONE"}
    spans: List[Dict] = []

    # --- REGEX detekcije ---
    if "EMAIL" in want:
        for m in EMAIL_RE.finditer(text):
            spans.append({"start": m.start(), "end": m.end(), "label": "EMAIL", "value": m.group(0)})

    if "OIB" in want:
        for m in OIB_FORMAT_RE.finditer(text):
            val = m.group(0)
            if is_valid_oib(val):
                spans.append({"start": m.start(), "end": m.end(), "label": "OIB", "value": val})

    if "IBAN" in want:
        for m in IBAN_CANDIDATE_RE.finditer(text):
            val = m.group(1)
            if is_valid_iban(val, language=language):
                spans.append({"start": m.start(1), "end": m.end(1), "label": "IBAN", "value": val})

    if "CARD" in want:
        for m in PAN_RE.finditer(text):
            candidate = m.group(0)
            if is_card_number(candidate):
                spans.append({"start": m.start(), "end": m.end(), "label": "CARD", "value": candidate})

    if "PHONE" in want:
        spans.extend(detect_phones(text, language))

   
    ai_wanted: Optional[List[str]] = None
    if entities:
        ai_wanted = [e for e in entities if e in AI_SUPPORTED]  

    if ai_available():
        ai_spans = detect_ai_spans(text, language=language, wanted_entities=ai_wanted)
        spans.extend(ai_spans)

    # --- Dedupe & povrat ---
    if spans:
        spans = dedupe_overlaps(spans)
    return spans
