# services/core/ai_detector.py
from typing import List, Dict, Optional
import os

# Konfiguracija preko env varijabli (po potrebi)
AI_ENABLED = os.getenv("AI_ENABLED", "1") not in ("0", "false", "False")
AI_SCORE_THRESH = float(os.getenv("AI_SCORE_THRESH", "0.60"))

AI_SUPPORTED = {"PERSON", "ORGANIZATION", "LOCATION", "DATE_TIME", "ADDRESS"}

_analyzer = None
_ai_error = None


def _lang_for_ai(language: Optional[str]) -> str:
    # Za sada koristimo EN model kao best-effort i za hr/de/it...
    return "en"


def _init_analyzer():
    """Lazy init Presidio AnalyzerEngine s ispravnim Spacy NLP engineom."""
    global _analyzer, _ai_error
    if _analyzer is not None or _ai_error:
        return

    if not AI_ENABLED:
        _ai_error = "AI disabled by AI_ENABLED=0"
        return

    try:
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider

        # Ispravan način inicijalizacije (preporuka Presidio): preko NlpEngineProvider
        nlp_conf = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_lg"}],
        }
        provider = NlpEngineProvider(nlp_configuration=nlp_conf)
        nlp_engine = provider.create_engine()

        _analyzer = AnalyzerEngine(
            nlp_engine=nlp_engine,
            supported_languages=["en"],
        )
        print("[AI] Presidio analyzer initialized (en_core_web_lg).")
    except Exception as e:
        _ai_error = f"Presidio init failed: {e}"
        _analyzer = None
        print(f"[AI] { _ai_error }")


def ai_available() -> bool:
    _init_analyzer()
    return _analyzer is not None


def detect_ai_spans(
    text: str,
    language: Optional[str] = None,
    wanted_entities: Optional[List[str]] = None,
) -> List[Dict]:
    """
    Vrati listu: {"start": int, "end": int, "label": str, "value": str}
    """
    _init_analyzer()
    if _analyzer is None:
        return []

    want = list(AI_SUPPORTED if not wanted_entities else set(wanted_entities) & AI_SUPPORTED)
    if not want:
        return []

    lang = _lang_for_ai(language)

    results = _analyzer.analyze(
        text=text,
        language=lang,
        entities=want,
        score_threshold=AI_SCORE_THRESH,
    )

    spans: List[Dict] = []
    for r in results:
        spans.append(
            {
                "start": int(r.start),
                "end": int(r.end),
                "label": r.entity_type,
                "value": text[int(r.start) : int(r.end)],
            }
        )
    return spans

