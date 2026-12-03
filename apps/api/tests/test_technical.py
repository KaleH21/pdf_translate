import json

from docutranslate.technical import Profile, exact_target
from docutranslate.technical import suggestions as memory_matches
from docutranslate.translation.protection import missing_technical, protect, restore
from docutranslate.translation.terminology import Term, detect_domain, effective_terms
from docutranslate.worker import process_one
from tests.pdf_fixtures import FixtureProvider, native_pdf
from tests.test_pdf_mvp import browser, upload


def test_domain_longest_match_and_extended_protection():
    assert detect_domain("A neural network uses deep learning.")[0] == "deep_learning"
    assert detect_domain("An unidentified document.")[0] == "general"
    terms = effective_terms(
        "deep_learning",
        [
            Term(source="network", target="mạng"),
            Term(
                source="neural network",
                target="mạng thần kinh",
                mode="bilingual",
                verified=True,
            ),
            Term(source="backpropagation", mode="preserve"),
        ],
    )
    source = (
        "Neural network backpropagation networked models use H2O, RX-401, "
        "2.30 ± 0.10 mg/dL, user@example.org, https://example.org/a?q=1, "
        "and \\(v=IR\\) (Smith et al., 2021)."
    )
    text, values = protect(source, terms)
    actual = restore(text, values)
    assert actual is not None
    assert actual.startswith(
        "mạng thần kinh (Neural network) backpropagation networked"
    )
    assert not missing_technical(source, actual)
    assert missing_technical(source, actual.replace("RX-401", "RX-410"))
    assert restore(text.replace("XQ1", "XQ99", 1), values) is None


def run_translation(client, settings, engine, *, domain=None, glossary=None):
    doc_id = upload(client, native_pdf(technical=True)).json()["id"]
    job = client.post(
        "/api/v1/jobs",
        json={"document_id": doc_id, "domain": domain, "glossary_id": glossary},
    ).json()
    assert process_one(engine, settings, FixtureProvider)
    state = client.get(f"/api/v1/jobs/{job['id']}").json()
    assert state["status"] == "COMPLETED", state
    return doc_id, state


def first_segment(client, doc_id):
    return client.get(f"/api/v1/documents/{doc_id}/segments?page_number=1").json()[
        "items"
    ][0]


def test_edit_memory_isolation_transfer_and_export_invalidation(environment):
    settings, engine = environment
    client = browser(settings)
    custom = {
        "name": "Lab",
        "domain": "engineering",
        "terms": [
            {
                "source": "supply voltage",
                "target": "điện áp nguồn",
                "mode": "bilingual",
                "verified": True,
            }
        ],
    }
    glossary = client.post("/api/v1/glossaries", json=custom).json()
    glossary_id = glossary["id"]
    doc_id, job = run_translation(
        client, settings, engine, domain="engineering", glossary=glossary_id
    )
    segment = first_segment(client, doc_id)
    assert "điện áp nguồn (supply voltage)" in segment["translated_text"]
    path = f"/api/v1/documents/{doc_id}"
    profile = client.get(f"{path}/profile").json()
    assert profile["glossary_version"] == 1
    export = client.post(f"{path}/exports").json()
    edit = {
        "translated_text": "Điện áp nguồn (supply voltage) là 3.50 V [12].",
        "revision": 0,
        "verify": True,
    }
    edit_route = f"{path}/segments/{segment['id']}"
    assert client.patch(edit_route, json=edit).status_code == 409
    assert process_one(engine, settings, FixtureProvider)
    assert (
        client.patch(
            edit_route,
            json=edit
            | {
                "translated_text": "Nguồn là 4.50 V [12].",
            },
        ).json()["error"]["code"]
        == "PROTECTED_CONTENT_MISMATCH"
    )
    assert client.patch(edit_route, json=edit).json()["origin"] == "HUMAN"
    assert (
        client.patch(edit_route, json=edit).json()["error"]["code"] == "EDIT_CONFLICT"
    )
    assert first_segment(client, doc_id)["id"] == segment["id"]
    assert client.get(f"/api/v1/jobs/{job['id']}").json()["revision"] > job["revision"]
    download = f"/api/v1/exports/{export['id']}/download"
    assert client.get(download).status_code == 409
    assert client.post(f"{path}/exports").json()["id"] == export["id"]
    assert process_one(engine, settings, FixtureProvider)
    assert client.get(download).status_code == 200

    same, _ = run_translation(
        client, settings, engine, domain="engineering", glossary=glossary_id
    )
    reused = first_segment(client, same)
    assert reused["origin"] == "MEMORY"
    assert reused["translated_text"] == edit["translated_text"]
    same_path = f"/api/v1/documents/{same}/segments/{reused['id']}/suggestions"
    suggestions = client.get(same_path).json()
    assert suggestions[0]["verified"] and suggestions[0]["context_matches"]

    different, _ = run_translation(
        client, settings, engine, domain="finance", glossary=glossary_id
    )
    assert first_segment(client, different)["origin"] == "MODEL"
    updated = client.put(f"/api/v1/glossaries/{glossary_id}", json=custom).json()
    assert updated["version"] == 2
    new_version, _ = run_translation(
        client, settings, engine, domain="engineering", glossary=glossary_id
    )
    assert first_segment(client, new_version)["origin"] == "MODEL"
    assert client.get(f"{path}/profile").json()["context_key"] == profile["context_key"]

    for format in ("json", "csv"):
        transfer = client.get(
            f"/api/v1/glossaries/{glossary_id}/export?format={format}"
        )
        imported = client.post(
            "/api/v1/glossaries/import",
            json={
                "format": format,
                "data": transfer.text,
                "domain": "engineering",
                "name": "Copy",
            },
        )
        assert imported.json()["terms"] == glossary["terms"]
    exported_memory = client.get(
        "/api/v1/translation-memory/export?domain=engineering"
    ).json()
    assert any(
        item["verified"] and item["target"] == edit["translated_text"]
        for item in exported_memory
    )
    tampered = [
        exported_memory[0]
        | {
            "source": "3.50 V",
            "target": "3.5 V",
            "verified": True,
        }
    ]
    assert (
        client.post(
            "/api/v1/translation-memory/import",
            json={"format": "json", "data": json.dumps(tampered)},
        ).status_code
        == 422
    )
    assert client.delete(path).status_code == 204
    assert not any(
        item["verified"]
        for item in client.get(
            "/api/v1/translation-memory/export?domain=engineering"
        ).json()
    )
    only_verified = [item for item in exported_memory if item["verified"]]
    restored = client.post(
        "/api/v1/translation-memory/import",
        json={"format": "json", "data": json.dumps(only_verified)},
    )
    assert restored.json()["imported"] == 1
    frozen = Profile.model_validate(profile)
    fuzzy_source = only_verified[0]["source"].replace(
        "supply voltage", "regulated supply voltage"
    )
    with engine.connect() as connection:
        assert exact_target(connection, frozen, fuzzy_source, "paragraph") is None
        matches = memory_matches(connection, frozen, fuzzy_source, "paragraph")
        assert any(
            option.verified and not option.exact and option.context_matches
            for option in matches
        )
    csv_export = client.get(
        "/api/v1/translation-memory/export?format=csv&domain=engineering"
    )
    csv_restore = client.post(
        "/api/v1/translation-memory/import",
        json={"format": "csv", "data": csv_export.text},
    )
    assert csv_restore.json()["imported"] > 0
    assert client.delete(f"/api/v1/glossaries/{glossary_id}").status_code == 204
    assert (
        client.get(f"/api/v1/documents/{same}/profile").json()["glossary_id"]
        == glossary_id
    )
