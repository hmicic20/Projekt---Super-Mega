from fastapi.testclient import TestClient
from services.api.main import app

client = TestClient(app)

def post_mask(payload: dict):
    r = client.post("/mask-text", json=payload)
    assert r.status_code == 200, r.text
    return r.json()

def contains_any(haystack: str, needles: list[str]) -> bool:
    return any(n in haystack for n in needles)

# --- HR / hrvatski -----------------------------------------------------------

def test_hr_email_oib_iban_card_phone_placeholder():
    payload = {
        "text": (
            "Kontakt: ivan.peric@example.com, OIB 12345678903, "
            "IBAN HR1210010051863000160, kartica 4111 1111 1111 1111, "
            "tel +385981234567"
        ),
        "policy": "placeholder",
        "language": "hr",
        "entities": ["EMAIL", "OIB", "IBAN", "CARD", "PHONE"],
    }
    data = post_mask(payload)
    masked = data["masked_text"]
    
    assert "ivan.peric@example.com" not in masked
    assert "12345678903" not in masked
    assert "HR1210010051863000160" not in masked
    assert "4111 1111 1111 1111" not in masked
    assert "+385981234567" not in masked

    assert contains_any(masked, ["[EMAIL]"])
    assert contains_any(masked, ["[OIB]"])
    assert contains_any(masked, ["[IBAN]"])
    assert contains_any(masked, ["[CARD]"])
    assert contains_any(masked, ["[PHONE]"])

    # meta
    ents = set(data["meta"]["found_entities"])
    for e in ["EMAIL", "OIB", "IBAN", "CARD", "PHONE"]:
        assert e in ents
    assert data["meta"]["count"] >= 5

def test_hr_oib_invalid_not_detected():
    payload = {
        "text": "OIB 12345678904",
        "policy": "placeholder",
        "language": "hr",
        "entities": ["OIB"],
    }
    data = post_mask(payload)
    assert "[OIB]" not in data["masked_text"]
    assert data["meta"]["count"] == 0

# --- DE / njemački -----------------------------------------------------------

def test_de_email_iban_phone():
    payload = {
        "text": "E-Mail max.mueller@mail.de, IBAN DE89370400440532013000, Tel 015112345678",
        "policy": "placeholder",
        "language": "de",
        "entities": ["EMAIL", "IBAN", "PHONE"],
    }
    data = post_mask(payload)
    masked = data["masked_text"]

    assert "max.mueller@mail.de" not in masked
    assert "DE89370400440532013000" not in masked
    assert "015112345678" not in masked

    ents = set(data["meta"]["found_entities"])
    for e in ["EMAIL", "IBAN", "PHONE"]:
        assert e in ents
    assert data["meta"]["count"] >= 3

def test_de_iban_invalid_not_detected():
    
    payload = {
        "text": "IBAN DE89370400440532013001",
        "policy": "placeholder",
        "language": "de",
        "entities": ["IBAN"],
    }
    data = post_mask(payload)
    assert "[IBAN]" not in data["masked_text"]
    assert data["meta"]["count"] == 0

# --- IT / talijanski ---------------------------------------------------------

def test_it_email_iban_phone():
    payload = {
        "text": "Email mario.rossi@example.it, IBAN IT60X0542811101000000123456, Telefono +393491234567",
        "policy": "placeholder",
        "language": "it",
        "entities": ["EMAIL", "IBAN", "PHONE"],
    }
    data = post_mask(payload)
    masked = data["masked_text"]

    assert "mario.rossi@example.it" not in masked
    assert "IT60X0542811101000000123456" not in masked
    assert "+393491234567" not in masked

    ents = set(data["meta"]["found_entities"])
    for e in ["EMAIL", "IBAN", "PHONE"]:
        assert e in ents
    assert data["meta"]["count"] >= 3

# --- Kartice (Luhn) ----------------------------------------------------------

def test_card_luhn_invalid_not_detected():
    payload = {
        "text": "Broj kartice 4111 1111 1111 1112",  # 1 znamenka kriva -> Luhn fail
        "policy": "placeholder",
        "language": "hr",
        "entities": ["CARD"],
    }
    data = post_mask(payload)
    assert "[CARD]" not in data["masked_text"]
    assert data["meta"]["count"] == 0
