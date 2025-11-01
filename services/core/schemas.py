from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

# --- Policies ---
MaskPolicy = Literal["placeholder", "pseudonym", "fpe"]

# --- Language enum ---
class LanguageEnum(str, Enum):
    hr = "hr"
    en = "en"
    de = "de"
    it = "it"
    ba = "ba"
    at = "at"
    si = "si"

# --- Svi podržani entiteti (regex + AI) ---
EntityLiteral = Literal[
    # AI-based
    "PERSON", "ORGANIZATION", "LOCATION", "DATE_TIME", "ADDRESS",
    # regex/rule-based
    "EMAIL", "PHONE", "IBAN", "OIB", "CARD"
]

# --- /mask-text ---
class MaskTextRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language: Optional[LanguageEnum] = "hr"
    policy: MaskPolicy = "placeholder"
    entities: Optional[List[EntityLiteral]] = None
    consistency_scope: Optional[Literal["document", "user", "system"]] = "document"

class MaskTextResponse(BaseModel):
    masked_text: str
    meta: Dict[str, Any]

# --- /mask-json ---
class MaskJsonRequest(BaseModel):
    data: Any = Field(alias="json")
    fields: List[str] | None = None
    language: Optional[LanguageEnum] = "hr"
    policy: MaskPolicy = "placeholder"
    entities: Optional[List[EntityLiteral]] = None
    consistency_scope: Optional[Literal["document", "user", "system"]] = "document"

    class Config:  
        allow_population_by_field_name = True

class MaskJsonResponse(BaseModel):
    masked_json: Any
    meta: Dict[str, Any]
