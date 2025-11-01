from fastapi import FastAPI
from services.core.schemas import (
    MaskTextRequest, MaskTextResponse,
    MaskJsonRequest, MaskJsonResponse
)
from services.core.detector import detect_spans
from services.core.masker import apply_spans_mask
from services.core.json_masker import mask_json_any
from fastapi import Depends
from services.core.auth import get_current_subject
from services.core.ai_detector import detect_ai_spans, ai_available, AI_SUPPORTED
from services.core.json_masker import mask_json_any
from services.core.ai_detector import ai_available

app = FastAPI(title="Smart Data Masking API", version="0.3.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/mask-text", response_model=MaskTextResponse)
def mask_text(req: MaskTextRequest, sub: str = Depends(get_current_subject)):
    spans = detect_spans(req.text, entities=req.entities, language=req.language)

    masked = apply_spans_mask(req.text, spans, req.policy)

    # Ako je AI aktivan i pronašao AI-entitete, označi to u meta
    AI_SET = {"PERSON","ORGANIZATION","LOCATION","DATE_TIME","ADDRESS"}
    ai_found = any(s["label"] in AI_SET for s in spans)
    model_tag = "regex+AI (Presidio)" if ai_found and ai_available() else "regex+rules"

    meta = {
        "found_entities": [s["label"] for s in spans],
        "count": len(spans),
        "policy": req.policy,
        "language": req.language,
        "model": model_tag,
    }
    return MaskTextResponse(masked_text=masked, meta=meta)

@app.post("/mask-json", response_model=MaskJsonResponse)
def mask_json(req: MaskJsonRequest, sub: str = Depends(get_current_subject)):
    result = mask_json_any(
        js=req.data,                               # Field(alias="json")
        policy=req.policy,
        language=req.language.value if hasattr(req.language, "value") else req.language,
        entities=req.entities,
        fields=req.fields,
        _consistency={},                           # shared map za stabilne pseudonime, može i None
    )
    return MaskJsonResponse(
        masked_json=result["masked_json"],
        meta=result["meta"],
    )