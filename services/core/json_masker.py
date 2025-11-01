# services/core/json_masker.py
from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple

from services.core.detector import detect_spans
from services.core.masker import apply_spans_mask

AI_SET = {"PERSON", "ORGANIZATION", "LOCATION", "DATE_TIME", "ADDRESS"}

class JsonMaskResult(Dict[str, Any]):
    masked: Any
    found_entities: List[str]
    masked_fields: int
    ai_hits: int
    regex_hits: int


def _mask_string(
    s: str,
    policy: str,
    language: Optional[str],
    entities: Optional[List[str]],
    consistency: Optional[Dict[str, str]] = None,
) -> Tuple[str, List[str], int, int]:
    """Maskiraj jedan string i vrati (masked, labels, ai_hits, regex_hits)."""
    spans = detect_spans(s, entities=entities, language=language)
    if not spans:
        return s, [], 0, 0

    masked = apply_spans_mask(s, spans, policy, consistency_map=consistency)

    labels = [sp["label"] for sp in spans]
    ai_hits = sum(1 for l in labels if l in AI_SET)
    regex_hits = len(labels) - ai_hits
    return masked, labels, ai_hits, regex_hits


def mask_json_any(
    js: Any,
    policy: str = "placeholder",
    language: Optional[str] = None,
    entities: Optional[List[str]] = None,
    fields: Optional[List[str]] = None,
    *,
    _consistency: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Rekurzivno prođi kroz JSON (dict/list/prim) i maskiraj sve string vrijednosti.
    Ako je 'fields' zadano, maskiraju se samo ta top-level polja (ključ u dictu).
    """
    found: List[str] = []
    masked_fields = 0
    ai_hits = 0
    regex_hits = 0

    def _walk(node: Any, *, only_selected: bool = False) -> Any:
        nonlocal found, masked_fields, ai_hits, regex_hits

        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                sel = (fields is not None) and (k in fields)
                out[k] = _walk(v, only_selected=sel if fields is not None else only_selected)
            return out

        if isinstance(node, list):
            return [_walk(x, only_selected=only_selected) for x in node]

        if isinstance(node, str):
            if fields is not None and not only_selected:
                return node
            masked, labels, ai_c, regex_c = _mask_string(
                node, policy, language, entities, consistency=_consistency
            )
            if labels:
                found.extend(labels)
                masked_fields += 1
                ai_hits += ai_c
                regex_hits += regex_c
            return masked
        return node

    masked = _walk(js)
    return {
        "masked_json": masked,
        "meta": {
            "masked_fields": masked_fields,
            "found_entities": sorted(set(found)),
            "count": len(found),
            "ai_hits": ai_hits,
            "regex_hits": regex_hits,
            "policy": policy,
            "language": language or "hr",
            "model": "regex+AI (Presidio)" if ai_hits > 0 else "regex+rules",
        },
    }
