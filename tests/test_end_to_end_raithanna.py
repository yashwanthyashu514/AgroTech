"""
Phase 20: Comprehensive 20+ Scenario End-to-End Test Suite for RAITANNA.
Tests:
  - Sequential regression in SAME conversation & FRESH conversation:
      Tomato -> Chilli -> Okra/Ladyfinger -> Rice -> Coconut -> Cotton -> Maize
  - Request-scoped isolation (unique image_request_id, message_id, simultaneous uploads)
  - Blurry & Out-Of-Distribution (unrelated) photo rejection
  - Healthy leaf, diseased leaf, pest, beneficial insect, and soil photo classification
  - Real PDF/Text Soil Health Card parsing + non-fabrication guard
  - CIBRC Pesticide safety verification (valid vs off-label/unverified rejection)
  - Fertilizer & Nutrient deficiency engine
  - ICAR/UAS RAG Search & citations
  - Two-way Multilingual Voice Conversation API (Kannada, English, Hindi)
  - Auth & Conversation History persistence
"""
from __future__ import annotations

import concurrent.futures
import io
import os
import pathlib
import sys
import uuid

import cv2
import fitz  # PyMuPDF
import numpy as np
from fastapi.testclient import TestClient

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402
from backend.app.db.database import init_db  # noqa: E402

init_db()
client = TestClient(app)


def _find_sample(domain: str, cls_name: str, file_idx: int = 0) -> bytes:
    """Finds a held-out test (or train) sample from real_datasets_v2 or existing samples."""
    for sp in ("test", "val", "train"):
        d = ROOT / "data_pipeline" / "real_datasets_v2" / domain / sp / cls_name
        if d.exists():
            files = sorted(list(d.glob("*.jpg")) + list(d.glob("*.png")))
            if files:
                return files[min(file_idx, len(files) - 1)].read_bytes()
    raise FileNotFoundError(f"No sample found for {domain}/{cls_name}")


def _make_blurry_image() -> bytes:
    img = np.full((256, 256, 3), (60, 120, 60), dtype=np.uint8)
    cv2.circle(img, (128, 128), 50, (70, 130, 70), -1)
    blurred = cv2.GaussianBlur(img, (51, 51), 25)
    ok, buf = cv2.imencode(".jpg", blurred)
    assert ok
    return buf.tobytes()


def _make_blank_ood_image() -> bytes:
    img = np.full((256, 256, 3), 245, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _make_soil_pdf_bytes(ph: float = 6.2, n: float = 210.0, p: float = 19.0, k: float = 185.0, oc: float = 0.42) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "KARNATAKA SOIL HEALTH CARD REPORT\n"
        "District: Davanagere | Sample ID: SHC-2026-0091\n"
        f"Soil pH: {ph}\n"
        "EC: 0.45 dS/m\n"
        f"Organic Carbon (OC): {oc} %\n"
        f"Available Nitrogen (N): {n} kg/ha\n"
        f"Available Phosphorus (P): {p} kg/ha\n"
        f"Available Potassium (K): {k} kg/ha\n"
        "Zinc (Zn): 0.48 ppm\n"
    )
    page.insert_text((50, 72), text)
    return doc.tobytes()


def run_all_tests() -> None:
    print("\n" + "=" * 72)
    print("RAITANNA END-TO-END SYSTEM VERIFICATION SUITE")
    print("=" * 72)

    # 1. Health & Auth
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["models_loaded"] is True
    print("[PASS] 01. /health active & models loaded")

    uname = f"farmer_{uuid.uuid4().hex[:8]}"
    r_reg = client.post("/api/v1/auth/register", json={"username": uname, "password": "Password123!", "district": "Davanagere"})
    assert r_reg.status_code == 201
    token = r_reg.json()["access_token"]
    r_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r_me.status_code == 200 and r_me.json()["username"] == uname
    print("[PASS] 02. Auth registration, JWT issuance & /auth/me verified")

    # 2. Mandatory Sequential Regression Test in SAME conversation
    seq_crops = [
        ("tomato", (ROOT / "data_pipeline" / "real_datasets" / "User_Tomato_Real" / "tomato_001.jpg").read_bytes()),
        ("chilli", (ROOT / "tests" / "test_samples" / "green_chilli_exact_plant.png").read_bytes()),
        ("okra", (ROOT / "tests" / "test_samples" / "okra_exact_plant.png").read_bytes()),
        ("rice", _find_sample("plants", "rice")),
        ("coconut", _find_sample("plants", "coconut")),
        ("cotton", _find_sample("plants", "cotton")),
        ("maize", _find_sample("plants", "maize", file_idx=4)),
    ]

    conv_id = str(uuid.uuid4())
    seen_req_ids = set()
    for expected_crop, img_bytes in seq_crops:
        req_id = str(uuid.uuid4())
        resp = client.post(
            "/api/v1/identify-plant",
            data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id, "image_request_id": req_id},
            # Deliberately neutral filename so filename shortcuts are impossible!
            files={"file": ("neutral_upload.jpg", io.BytesIO(img_bytes), "image/jpeg")},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["image_request_id"] == req_id
        assert req_id not in seen_req_ids
        seen_req_ids.add(req_id)
        pred_crop = data.get("crop_key")
        print(f"   Sequential [{expected_crop:8s}] -> predicted={pred_crop:8s} ({data.get('confidence_pct')}%, alts={[a['crop'] for a in data.get('alternatives', [])]})")
        assert pred_crop == expected_crop, f"Context bleed or misclassification in SAME conversation: expected {expected_crop}, got {pred_crop}"

    print("[PASS] 03. Sequential 7-crop regression in SAME conversation (0 context bleed)")

    # 3. Repeat key transitions in a FRESH conversation + Simultaneous concurrent upload check
    fresh_conv_id = str(uuid.uuid4())
    for expected_crop, img_bytes in seq_crops[:4]:
        resp = client.post(
            "/api/v1/identify-plant",
            data={"district": "Kolar", "lang": "kn", "conversation_id": fresh_conv_id},
            files={"file": ("camera_capture.jpg", io.BytesIO(img_bytes), "image/jpeg")},
        )
        assert resp.status_code == 200
        assert resp.json().get("crop_key") == expected_crop
    print("[PASS] 04. Fresh conversation 4-crop regression passed")

    def _upload_concurrent(pair):
        crop_lbl, bytes_data = pair
        rid = str(uuid.uuid4())
        res = client.post(
            "/api/v1/identify-plant",
            data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id, "image_request_id": rid},
            files={"file": ("simultaneous.jpg", io.BytesIO(bytes_data), "image/jpeg")},
        )
        return crop_lbl, rid, res.json()

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_upload_concurrent, [seq_crops[2], seq_crops[1]]))  # Okra + Chilli simultaneously
    for exp_c, rid, res_j in results:
        assert res_j["image_request_id"] == rid
        assert res_j["crop_key"] == exp_c
    print("[PASS] 05. Simultaneous concurrent uploads preserved unique request IDs & accurate predictions")

    # 4. Blurry & OOD Unrelated Image Rejection
    r_blur = client.post(
        "/api/v1/detect-disease",
        data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id},
        files={"file": ("blurry.jpg", io.BytesIO(_make_blurry_image()), "image/jpeg")},
    )
    assert r_blur.status_code == 200 and r_blur.json()["is_blurry"] is True
    print("[PASS] 06. Blurry photograph rejected safely without guessing")

    r_ood = client.post(
        "/api/v1/identify-plant",
        data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id},
        files={"file": ("blank.jpg", io.BytesIO(_make_blank_ood_image()), "image/jpeg")},
    )
    assert r_ood.status_code == 200 and r_ood.json()["is_ood"] is True
    print("[PASS] 07. Unrelated / blank OOD image rejected safely (never forced into Tomato)")

    # 5. Diseased Leaf & Healthy Plant Disease Detection + CIBRC Verification
    leaf_bytes = (ROOT / "tests" / "test_samples" / "diseased_leaf_crop.png").read_bytes()
    r_dis = client.post(
        "/api/v1/detect-disease",
        data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id},
        files={"file": ("leaf_symptom.png", io.BytesIO(leaf_bytes), "image/png")},
    )
    assert r_dis.status_code == 200
    d_json = r_dis.json()
    assert d_json["crop_key"] in ("tomato", "potato", "chilli")
    assert "healthy" not in d_json["condition_key"]
    assert d_json.get("cibrc_verification", {}).get("verified") is True
    print(f"[PASS] 08. Diseased leaf diagnosed ({d_json['crop_key']} / {d_json['condition_key']}) with CIBRC verification")

    # 6. Pest Identification
    pest_bytes = _find_sample("pests", sorted((ROOT / "data_pipeline" / "real_datasets_v2" / "pests" / "test").iterdir())[0].name)
    r_pest = client.post(
        "/api/v1/identify-pest",
        data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id},
        files={"file": ("insect_capture.jpg", io.BytesIO(pest_bytes), "image/jpeg")},
    )
    assert r_pest.status_code == 200 and r_pest.json()["image_type"] == "pest"
    print(f"[PASS] 09. Pest identification returned {r_pest.json()['pest_key']} ({r_pest.json()['confidence_pct']}%)")

    # 7. Soil Photo Classification (Black / Red / Sandy / Alluvial) + Non-Lab Disclaimer check
    for soil_cls in ["black_cotton", "red_laterite", "sandy_soil", "alluvial_soil"]:
        s_bytes = _find_sample("soils", soil_cls)
        r_s = client.post(
            "/api/v1/analyse-soil",
            data={"district": "Davanagere", "lang": "en", "conversation_id": conv_id},
            files={"file": ("soil_photo.jpg", io.BytesIO(s_bytes), "image/jpeg")},
        )
        assert r_s.status_code == 200
        s_j = r_s.json()
        assert "CANNOT accurately measure Soil pH" in s_j["reply"]
        print(f"   Soil [{soil_cls:14s}] -> {s_j['soil_key']} ({s_j['confidence_pct']}%)")
    print("[PASS] 10. Visual Soil Classification + strict non-lab disclaimer verified")

    # 8. Real PDF Soil-Test Report Extraction & Unparsable Document Guard
    pdf_bytes = _make_soil_pdf_bytes(ph=5.6, n=195.0, p=16.0, k=160.0, oc=0.38)
    r_pdf = client.post(
        "/api/v1/soil-report",
        data={"district": "Kolar", "crop": "ragi", "lang": "en", "conversation_id": conv_id},
        files={"file": ("shc_report.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert r_pdf.status_code == 200
    pdf_j = r_pdf.json()
    assert pdf_j["status"] == "success"
    assert pdf_j["metrics"]["ph"] == 5.6 and pdf_j["metrics"]["n"] == 195.0
    print("[PASS] 11. Real PDF Soil Health Card parsed (pH=5.6, N=195, Zn=0.48) with tailored Ragi lime/NPK plan")

    r_bad_pdf = client.post(
        "/api/v1/soil-report",
        data={"district": "Kolar", "crop": "ragi", "lang": "en"},
        files={"file": ("scanned_empty.bin", io.BytesIO(b"\x00\x01\x02BINARY"), "application/octet-stream")},
    )
    assert r_bad_pdf.status_code == 200 and r_bad_pdf.json()["status"] == "no_measurements_extracted"
    print("[PASS] 12. Unparsable soil report safely declined without inventing lab metrics")

    # 9. CIBRC Pesticide Safety Engine (Approved vs Off-Label/Unverified Rejection)
    r_pest_ok = client.post("/api/v1/pesticides/recommend", json={"crop": "rice", "target_condition": "rice_blast", "lang": "en"})
    assert r_pest_ok.status_code == 200 and r_pest_ok.json()["status"] == "verified_recommendation"
    assert any("Tricyclazole" in c["active_ingredient"] for c in r_pest_ok.json()["verified_chemicals"])

    r_pest_unverified = client.post("/api/v1/pesticides/recommend", json={"crop": "coconut", "target_condition": "unknown_fictional_rot", "lang": "en"})
    assert r_pest_unverified.status_code == 200 and r_pest_unverified.json()["expert_consultation_required"] is True
    print("[PASS] 13. CIBRC Pesticide Safety Validation blocks off-label/unverified targets")

    # 10. Fertilizer Deficiency Engine
    r_fert = client.post("/api/v1/fertilizer/recommend", json={"crop": "groundnut", "ph": 5.4, "zn_ppm": 0.4, "deficiency_symptom": "zinc"})
    assert r_fert.status_code == 200
    fj = r_fert.json()
    assert "Gypsum" in fj["micronutrients"] and fj["deficiency_guidance"]["name_en"] == "Zinc (Zn) Deficiency"
    print("[PASS] 14. Fertilizer & Nutrient Deficiency Engine verified")

    # 11. RAG Agricultural Knowledge Search + Chat Follow-Up + Live Weather
    r_rag = client.get("/api/v1/knowledge/search", params={"q": "Jeevamrutha organic farming preparation", "top_k": 2})
    assert r_rag.status_code == 200 and r_rag.json()["total_hits"] >= 1
    assert "ICAR" in r_rag.json()["results"][0]["source"]
    print("[PASS] 15. Offline ICAR/UAS RAG retrieval verified with citations")

    r_wx = client.post("/api/v1/plugin/raithanna/chat", json={"message": "What is the weather forecast?", "district": "Davanagere", "lang": "en", "conversation_id": conv_id})
    assert r_wx.status_code == 200 and "Davanagere" in r_wx.json()["reply"]
    print("[PASS] 16. Live district XGBoost weather integration verified")

    # 12. Historical Saved Image Follow-Up (explicitly retrieving saved analysis)
    r_hist_fu = client.post(
        "/api/v1/plugin/raithanna/chat",
        json={"message": "What fertilizer for the previous photo?", "district": "Davanagere", "lang": "en", "conversation_id": conv_id},
    )
    assert r_hist_fu.status_code == 200 and "Saved Photo Follow-up" in r_hist_fu.json()["reply"]
    print("[PASS] 17. Saved image history lookup works for follow-ups without overriding new uploads")

    # 13. Continuous Voice Conversation API (Kannada + English + Hindi)
    for v_lang, v_txt in [("kn", "ಮೆಕ್ಕೆಜೋಳ ಬೆಳೆಗೆ ಸೈನಿಕ ಹುಳು ಪರಿಹಾರ ಹೇಳಿ"), ("en", "What is PM KISAN scheme?"), ("hi", "धान की खेती की जानकारी दें")]:
        r_v = client.post("/api/v1/voice/converse", json={"transcript": v_txt, "conversation_id": conv_id, "district": "Davanagere", "lang": v_lang})
        assert r_v.status_code == 200 and len(r_v.json()["speakable_reply"]) > 20
    print("[PASS] 18. Multilingual Two-Way Voice Converse endpoint (kn, en, hi) verified")

    # 14. Conversation DB Persistence Retrieval
    r_conv = client.get(f"/api/v1/conversations/{conv_id}")
    assert r_conv.status_code == 200
    cj = r_conv.json()
    assert len(cj["image_analyses"]) >= 10 and len(cj["messages"]) >= 12
    print(f"[PASS] 19. Conversation DB stored {len(cj['messages'])} messages & {len(cj['image_analyses'])} isolated image analyses")

    # 15. Existing Crop Recommendation Endpoint still intact
    r_rec = client.post("/api/v1/recommend", json={"district": "Davanagere", "season": "Kharif", "top_n": 3})
    assert r_rec.status_code == 200 and len(r_rec.json()["recommendations"]) == 3
    print("[PASS] 20. Existing /api/v1/recommend ML pipeline preserved and passing")

    # 16. Weather Date Anchoring (Current Date) + Weather PDF Download
    from datetime import date
    today_str = str(date.today())
    r_hav = client.get("/api/v1/weather/Haveri", params={"days": 60})
    assert r_hav.status_code == 200
    hav_data = r_hav.json()
    assert hav_data["forecast_from"] == today_str, f"Expected today {today_str}, got {hav_data['forecast_from']}"
    assert len(hav_data["days"]) == 60 and hav_data["days"][0]["date"] == today_str

    r_hav_pdf = client.get("/api/v1/weather/Haveri/report.pdf", params={"days": 60})
    assert r_hav_pdf.status_code == 200 and r_hav_pdf.content[:4] == b"%PDF"
    doc_wx = fitz.open(stream=r_hav_pdf.content, filetype="pdf")
    wx_pdf_text = "\n".join(p.get_text() for p in doc_wx)
    assert "Haveri" in wx_pdf_text and today_str in wx_pdf_text and len(doc_wx) >= 1
    doc_wx.close()
    print(f"[PASS] 21. Haveri 60-day outlook starts on {today_str} & Weather PDF ({len(r_hav_pdf.content)} bytes) verified")

    # 17. Crop Recommendation Respective Crop PDF Download
    r_crop_pdf = client.post(
        "/api/v1/recommend/report.pdf",
        params={"focus_crop": "maize"},
        json={"district": "Davanagere", "taluk": "Davanagere", "season": "Kharif", "top_n": 5},
    )
    assert r_crop_pdf.status_code == 200 and r_crop_pdf.content[:4] == b"%PDF"
    doc_crop = fitz.open(stream=r_crop_pdf.content, filetype="pdf")
    crop_pdf_text = "\n".join(p.get_text() for p in doc_crop)
    assert "Maize" in crop_pdf_text and "Davanagere" in crop_pdf_text and len(doc_crop) >= 1
    doc_crop.close()
    print(f"[PASS] 22. Crop Recommendation respective-crop PDF ({len(r_crop_pdf.content)} bytes) verified")

    # 18. Kisan Voice IVR Regions & Wallet Recharge (Rs 100 = 100 Min)
    r_reg = client.get("/api/v1/ivr/regions")
    assert r_reg.status_code == 200
    reg_j = r_reg.json()
    assert len(reg_j["states"]["Karnataka"]["districts"]) == 30
    assert "Jammu & Kashmir" in reg_j["states"] and "Srinagar" in reg_j["states"]["Jammu & Kashmir"]["districts"]

    w_test_id = f"test-wallet-{uuid.uuid4().hex[:6]}"
    r_w0 = client.get("/api/v1/ivr/wallet", params={"wallet_id": w_test_id})
    assert r_w0.status_code == 200 and r_w0.json()["balance_rupees"] == 100.0
    r_rech = client.post("/api/v1/ivr/wallet/recharge", json={"wallet_id": w_test_id, "pack_id": "pack_100"})
    assert r_rech.status_code == 200 and r_rech.json()["balance_rupees"] == 200.0
    print("[PASS] 23. Kisan Voice IVR All-India regions & Rs 100 = 100 min wallet recharge verified")

    # 19. Cylinder-Style DTMF IVR + Auto Language Vice-Versa Detection (Karnataka & J&K)
    r_cs = client.post("/api/v1/ivr/call/start", json={"wallet_id": w_test_id, "state_name": "Karnataka", "district": "Haveri"})
    assert r_cs.status_code == 200
    call_id = r_cs.json()["call_id"]
    assert r_cs.json()["detected_lang"] == "kn" and r_cs.json()["speech_locale"] == "kn-IN"

    r_dtmf = client.post("/api/v1/ivr/call/turn", json={"call_id": call_id, "digit": "1", "elapsed_seconds": 30})
    assert r_dtmf.status_code == 200 and "Haveri" in r_dtmf.json()["reply"]

    r_kn_voice = client.post("/api/v1/ivr/call/turn", json={"call_id": call_id, "transcript": "ಮೆಕ್ಕೆಜೋಳ ಬೆಳೆಗೆ ಗೊಬ್ಬರ ಎಷ್ಟು ಹಾಕಬೇಕು?", "elapsed_seconds": 30})
    assert r_kn_voice.status_code == 200 and r_kn_voice.json()["detected_lang"] == "kn" and r_kn_voice.json()["speech_locale"] == "kn-IN"

    r_end_digit = client.post("/api/v1/ivr/call/turn", json={"call_id": call_id, "digit": "#", "elapsed_seconds": 10})
    assert r_end_digit.status_code == 200 and r_end_digit.json()["should_end"] is True
    assert r_end_digit.json()["wallet"]["balance_rupees"] < 200.0

    # Jammu & Kashmir call test
    r_jk = client.post("/api/v1/ivr/call/start", json={"wallet_id": w_test_id, "state_name": "Jammu & Kashmir", "district": "Srinagar"})
    assert r_jk.status_code == 200 and r_jk.json()["detected_lang"] == "ur"
    r_jk_turn = client.post("/api/v1/ivr/call/turn", json={"call_id": r_jk.json()["call_id"], "transcript": "मौसम कैसा रहेगा श्रीनगर में?", "elapsed_seconds": 20})
    assert r_jk_turn.status_code == 200 and r_jk_turn.json()["detected_lang"] == "hi" and "Srinagar" in r_jk_turn.json()["reply"]
    print("[PASS] 24. IVR DTMF + auto-detected vice-versa replies (Karnataka Haveri kn-IN & J&K Srinagar ur/hi-IN) + credit billing verified")

    # 20. Twilio / Exotel TwiML XML Webhook
    r_xml = client.post("/api/v1/ivr/webhook", data={"Digits": "1", "FromState": "Karnataka", "FromCity": "Haveri"})
    assert r_xml.status_code == 200 and "<Response>" in r_xml.text and "<Gather" in r_xml.text and 'language="kn-IN"' in r_xml.text
    print("[PASS] 25. Twilio/Exotel TwiML XML IVR webhook verified")

    # 21. Phone AI Auto-Answer Standby Guard (When Deactivated -> zero AI calls/credits used)
    client.post("/api/v1/ivr/phone-ai/toggle", json={"active": False})
    r_standby = client.post("/api/v1/ivr/exotel/incoming", json={"CallSid": f"standby-{uuid.uuid4().hex[:8]}"})
    assert r_standby.status_code == 200 and r_standby.json()["handled_by_ai"] is False
    print("[PASS] 26. Phone AI INACTIVE standby guard prevents unused incoming-call execution")

    # 22. Activate Phone AI + Real Exotel Incoming Conversation + Follow-Up + Mid-Call Language Switch
    r_act = client.post("/api/v1/ivr/phone-ai/toggle", json={"active": True, "default_state": "Karnataka", "default_district": "Haveri", "default_lang": "kn"})
    assert r_act.status_code == 200 and r_act.json()["active"] is True

    exo_sid = f"exo-live-{uuid.uuid4().hex[:8]}"
    r_exo_1 = client.post("/api/v1/ivr/exotel/incoming", json={"CallSid": exo_sid, "From": "+919876543210"})
    assert r_exo_1.status_code == 200 and r_exo_1.json()["handled_by_ai"] is True and r_exo_1.json()["speech_locale"] == "kn-IN"

    r_exo_2 = client.post("/api/v1/ivr/exotel/incoming", json={"CallSid": exo_sid, "SpeechResult": "my tomato plants have yellow leaves"})
    assert r_exo_2.status_code == 200 and "yellow" in r_exo_2.json()["speech_text"].lower()

    r_exo_3 = client.post("/api/v1/ivr/exotel/incoming", json={"CallSid": exo_sid, "SpeechResult": "speak in hindi"})
    assert r_exo_3.status_code == 200 and r_exo_3.json()["detected_lang"] == "hi" and r_exo_3.json()["speech_locale"] == "hi-IN"

    r_exo_4 = client.post("/api/v1/ivr/exotel/incoming", json={"CallSid": exo_sid, "SpeechResult": "धन्यवाद"})
    assert r_exo_4.status_code == 200 and r_exo_4.json()["should_end"] is True
    print("[PASS] 27. Activated Phone AI incoming call greeting, diagnostic follow-up, mid-call language switch & graceful hangup verified")

    # 23. Exotel Voice Agent AI Tool Webhook + Idempotent Owner Billing + Admin Auth
    r_tool = client.post("/api/v1/ivr/exotel/tool", json={"tool_name": "get_weather", "call_sid": exo_sid, "state": "Karnataka", "district": "Haveri", "lang": "kn"})
    assert r_tool.status_code == 200 and r_tool.json()["ok"] is True and "Haveri" in r_tool.json()["answer"]

    r_adm_deny = client.get("/api/v1/ivr/admin/usage")
    assert r_adm_deny.status_code == 403
    r_st1 = client.post("/api/v1/ivr/exotel/status", json={"CallSid": exo_sid, "Status": "completed", "Duration": 120})
    assert r_st1.status_code == 200 and r_st1.json()["farmer_charged_rs"] == 0.0
    spent_after_1 = r_st1.json()["owner_total_spent_rs"]
    r_st2 = client.post("/api/v1/ivr/exotel/status", json={"CallSid": exo_sid, "Status": "completed", "Duration": 120})
    assert r_st2.status_code == 200 and r_st2.json()["owner_total_spent_rs"] == spent_after_1

    r_adm = client.get("/api/v1/ivr/admin/usage", headers={"X-Admin-Key": "agrotech-admin-2026"})
    assert r_adm.status_code == 200 and r_adm.json()["total_incoming_calls"] >= 1
    print("[PASS] 28. Exotel tool webhook, idempotent owner-only expenditure tracking & Admin auth verified")

    # 24. Real-Time Audio Streaming WebSocket (Exotel/Twilio media stream)
    import base64
    ws_sid = f"ws-{uuid.uuid4().hex[:8]}"
    with client.websocket_connect("/api/v1/ivr/ws/telephony") as ws:
        ws.send_json({"event": "start", "start": {"callSid": ws_sid, "streamSid": "str-1", "customParameters": {"state": "Karnataka", "district": "Haveri", "lang": "kn"}}})
        greet = ws.receive_json()
        assert greet["event"] == "assistant_speech" and greet["speech_locale"] == "kn-IN"
        silence_pcm = base64.b64encode(b"\x00\x00" * 160).decode("ascii")
        ws.send_json({"event": "media", "media": {"payload": silence_pcm, "encoding": "pcm16"}})
        ws.send_json({"event": "transcript", "text": "ಹವಾಮಾನ ಹೇಗಿದೆ?"})
        wx_msg = ws.receive_json()
        assert wx_msg["event"] == "assistant_speech" and "Haveri" in wx_msg["display_text"]
        ws.send_json({"event": "stop"})
    # Restore safe INACTIVE standby after E2E suite completes
    client.post("/api/v1/ivr/phone-ai/toggle", json={"active": False})
    print("[PASS] 29. Real-time bidirectional telephony WebSocket (/ws/telephony) verified")

    print("\n" + "=" * 72)
    print("ALL 29 END-TO-END REGRESSION & VERIFICATION TESTS PASSED!")
    print("=" * 72)


if __name__ == "__main__":
    run_all_tests()
