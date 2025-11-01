from fastapi.testclient import TestClient
from services.api.main import app

client = TestClient(app)

def post_json(payload: dict):
    r = client.post("/mask-json", json=payload)
    assert r.status_code == 200, r.text
    return r.json()

def test_mask_json_detect_all_strings_hr():
    payload = {
        "json": {
            "name": "Ivan Perić",
            "email": "ivan.peric@example.com",
            "oib": "12345678903",
            "iban": "HR1210010051863000160",
            "card": "4111 1111 1111 1111",
            "tel": "+385981234567",
            "nested": {"email": "ana@test.hr"}
        },
        "policy": "placeholder",
        "language": "hr",
        "entities": ["EMAIL","OIB","IBAN","CARD","PHONE"]
    }
    data = post_json(payload)
    s = str(data["masked_json"])
    assert "[EMAIL]" in s
    assert "[OIB]" in s
    assert "[IBAN]" in s
    assert "[CARD]" in s
    assert "[PHONE]" in s

def test_mask_json_selected_fields_only():
    # maskiraj samo polja "email" i "phone"; ignoriraj ostalo
    payload = {
        "json": {
            "email": "mario.rossi@example.it",
            "phone": "+393491234567",
            "iban": "IT60X0542811101000000123456"
        },
        "fields": ["email","phone"],
        "policy": "placeholder",
        "language": "it",
        "entities": ["EMAIL","PHONE","IBAN"]  # IBAN postoji, ali nije u 'fields' → ne smije se dirati
    }
    data = post_json(payload)
    js = data["masked_json"]
    assert js["email"] == "[EMAIL]"
    assert js["phone"] == "[PHONE]"
    assert js["iban"] == "IT60X0542811101000000123456"
