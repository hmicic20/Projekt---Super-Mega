# services/core/masker.py
from typing import Dict, List, Optional

def apply_spans_mask(
    text: str,
    spans: List[Dict],
    policy: str = "placeholder",
    consistency_map: Optional[Dict[str, str]] = None,
) -> str:
    """
    Zamjenjuje označene dijelove teksta prema politici maskiranja.
    - placeholder: zamijeni sa [LABEL]
    - pseudonym: stabilan alias po vrijednosti (PERSON_001, EMAIL_001, ...)
    - fpe: za sad isto kao placeholder (ili implementiraj pravi FPE)
    """
    if consistency_map is None:
        consistency_map = {}

    # sortiraj po startu
    spans_sorted = sorted(spans, key=lambda s: s["start"])
    out = []
    last = 0

    for s in spans_sorted:
        start, end = int(s["start"]), int(s["end"])
        label = s.get("label", "PII")
        value = s.get("value", "")

        out.append(text[last:start])

        if policy == "placeholder":
            token = f"[{label}]"
        elif policy == "pseudonym":
            key = f"{label}:{value}".lower()
            if key not in consistency_map:
                idx = sum(1 for k in consistency_map.keys() if k.startswith(label.lower()+":")) + 1
                consistency_map[key] = f"{label}_{idx:03d}"
            token = consistency_map[key]
        elif policy == "fpe":
            token = f"[{label}]"
        else:
            token = f"[{label}]"

        out.append(token)
        last = end

    out.append(text[last:])
    return "".join(out)

