"""
Kisan Voice AI Telephone Helpline & Exotel Real-Time Telephony Router.
Mounted at /api/v1/ivr/*
Provides:
  - Phone Auto-Answer Toggle: GET/POST /api/v1/ivr/phone-ai/status & /toggle
  - Real Exotel Webhooks & Status Callbacks: /exotel/incoming, /exotel/tool, /exotel/status
  - Real-Time Bidirectional Audio WebSocket: WS /api/v1/ivr/ws/telephony
  - Admin-Only Owner Expenditure & Budget Endpoints: GET/POST /admin/usage & /admin/budget
  - Backwards-compatible CLI & TwiML Endpoints: /regions, /wallet, /call/*, /calls, /webhook
"""
from __future__ import annotations

import hmac
import html
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    Form,
    Header,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import SessionLocal, get_db
from backend.app.db.models import TelephonyCallRecord, VoiceCallSession, VoiceCreditWallet
from backend.app.services.ivr_agent import (
    DTMF_MENU_LABELS,
    LANGUAGE_PROFILES,
    STATE_LANGUAGE_REGISTRY,
    _generate_booking_ref,
    execute_agriculture_tool,
    get_welcome_prompt,
    process_ivr_turn,
    resolve_region,
)
from backend.app.services.telephony_service import (
    AudioStreamSession,
    bill_telephony_call_idempotent,
    get_admin_expenditure_summary,
    get_or_create_admin_wallet,
    get_telephony_config_status,
    mask_phone_number,
    record_telephony_error,
    verify_webhook_signature,
)

router = APIRouter(prefix="/ivr", tags=["Kisan Voice Phone Helpline"])

CREDIT_PACKS = {
    "pack_50": {"label": "Owner Budget Simulation Pack 50", "amount_rs": 50.0, "credits_rs": 50.0, "minutes": 50},
    "pack_100": {"label": "Owner Budget Simulation Pack 100", "amount_rs": 100.0, "credits_rs": 100.0, "minutes": 100},
    "pack_250": {"label": "Owner Budget Simulation Pack 300", "amount_rs": 250.0, "credits_rs": 300.0, "minutes": 300},
}


def _get_or_create_wallet(db: Session, wallet_id: str = "default_farmer") -> VoiceCreditWallet:
    wid = (wallet_id or "default_farmer").strip()[:80]
    w = db.query(VoiceCreditWallet).filter(VoiceCreditWallet.wallet_id == wid).first()
    if not w:
        w = VoiceCreditWallet(wallet_id=wid, balance_rupees=100.0, rate_per_minute_rs=1.0)
        db.add(w)
        db.commit()
        db.refresh(w)
    return w


def _wallet_dict(w: VoiceCreditWallet) -> Dict[str, Any]:
    rate = max(w.rate_per_minute_rs, 0.01)
    mins_left = round(w.balance_rupees / rate, 2)
    return {
        "wallet_id": w.wallet_id,
        "balance_rupees": round(w.balance_rupees, 2),
        "rate_per_minute_rs": round(w.rate_per_minute_rs, 2),
        "minutes_remaining": mins_left,
        "total_minutes_used": round(w.total_minutes_used, 2),
        "total_calls": int(w.total_calls),
        "helpline_notice": "Kisan Voice – Free Agricultural AI Helpline. No charges for farmers.",
        "packs": CREDIT_PACKS,
    }


def _verify_admin_key(x_admin_key: Optional[str] = Header(default=None)) -> None:
    expected = os.getenv("ADMIN_DASHBOARD_KEY", "agrotech-admin-2026").strip()
    if not x_admin_key or not hmac.compare_digest(x_admin_key.strip(), expected):
        raise HTTPException(status_code=403, detail="Admin passkey required (X-Admin-Key).")


class RechargeRequest(BaseModel):
    wallet_id: str = "default_farmer"
    pack_id: Optional[str] = "pack_100"
    custom_rupees: Optional[float] = Field(default=None, ge=1, le=10000)


class CallStartRequest(BaseModel):
    wallet_id: str = "default_farmer"
    state_name: Optional[str] = "Karnataka"
    district: Optional[str] = "Davanagere"
    preferred_lang: Optional[str] = None
    channel: str = "terminal_cli"


class CallTurnRequest(BaseModel):
    call_id: str
    digit: Optional[str] = None
    transcript: Optional[str] = None
    elapsed_seconds: int = Field(default=15, ge=0, le=3600)


class CallEndRequest(BaseModel):
    call_id: str
    total_duration_seconds: Optional[int] = Field(default=None, ge=0, le=7200)


class PhoneAIToggleRequest(BaseModel):
    active: bool
    default_state: Optional[str] = None
    default_district: Optional[str] = None
    default_lang: Optional[str] = None


class AdminBudgetUpdateRequest(BaseModel):
    monthly_budget_rs: Optional[float] = Field(default=None, ge=10, le=1000000)
    alert_threshold_pct: Optional[float] = Field(default=None, ge=10, le=100)
    telephony_rate_per_min_rs: Optional[float] = Field(default=None, ge=0.0, le=20.0)
    ai_rate_per_min_rs: Optional[float] = Field(default=None, ge=0.0, le=20.0)


class ExotelToolRequest(BaseModel):
    tool_name: str = "ask_raithanna"
    call_sid: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    lang: Optional[str] = None
    query: Optional[str] = None
    crop: Optional[str] = None
    season: Optional[str] = "Kharif"
    condition: Optional[str] = None


@router.get("/regions")
async def get_ivr_regions():
    """Return Indian states, Karnataka 30 districts with dialects, and supported speech languages."""
    states = {}
    for st, info in STATE_LANGUAGE_REGISTRY.items():
        states[st] = {
            "default_lang": info["default_lang"],
            "languages": info["languages"],
            "districts": info["districts"],
            "dialect_notes": info.get("dialect_notes", {}),
            "district_lang_override": info.get("district_lang_override", {}),
            "major_crops": info["major_crops"],
        }
    return {
        "states": states,
        "languages": LANGUAGE_PROFILES,
        "dtmf_menu": DTMF_MENU_LABELS,
    }


# ── Phone Call Auto-Answer Activation & Exotel Real-Call Endpoints ────────────

@router.get("/phone-ai/status")
async def get_phone_ai_status(db: Session = Depends(get_db)):
    """Return Phone Call AI activation state, Exotel setup status, and real incoming phone call monitor."""
    admin_w = get_or_create_admin_wallet(db)
    cfg = get_telephony_config_status()
    summary = get_admin_expenditure_summary(db)
    region = resolve_region(admin_w.default_state, admin_w.default_district, preferred_lang=admin_w.default_lang)

    return {
        "active": bool(admin_w.phone_ai_active),
        "default_state": admin_w.default_state,
        "default_district": admin_w.default_district,
        "default_lang": admin_w.default_lang,
        "region": region,
        "helpline_notice": "Kisan Voice – Free Agricultural AI Helpline. No charges for farmers.",
        "credit_protection_note": (
            "Phone AI credits are NEVER used on idle standby or web buttons. "
            "AI responds only to real incoming telephone calls when Activated."
        ),
        "provider_status": cfg,
        "active_calls": summary["active_calls"],
        "recent_telephony_calls": summary["recent_telephony_calls"],
    }


@router.post("/phone-ai/toggle")
async def toggle_phone_ai(req: PhoneAIToggleRequest, db: Session = Depends(get_db)):
    """Single Activate / Deactivate switch controlling whether AI answers incoming telephone calls."""
    admin_w = get_or_create_admin_wallet(db)
    admin_w.phone_ai_active = bool(req.active)
    if req.default_state:
        admin_w.default_state = req.default_state
    if req.default_district:
        admin_w.default_district = req.default_district
    if req.default_lang:
        admin_w.default_lang = req.default_lang
    db.commit()
    db.refresh(admin_w)

    cfg = get_telephony_config_status()
    region = resolve_region(admin_w.default_state, admin_w.default_district, preferred_lang=admin_w.default_lang)
    return {
        "active": bool(admin_w.phone_ai_active),
        "default_state": admin_w.default_state,
        "default_district": admin_w.default_district,
        "default_lang": admin_w.default_lang,
        "region": region,
        "status_message": (
            "ACTIVE: AI Call Answering is ON. Real incoming telephone calls will be answered automatically."
            if admin_w.phone_ai_active
            else "INACTIVE: AI Call Answering is OFF. No incoming calls will trigger AI or consume credits."
        ),
        "provider_status": cfg,
    }


@router.post("/exotel/incoming")
async def exotel_incoming_call(
    request: Request,
    x_exotel_signature: Optional[str] = Header(default=None),
    x_agrotech_signature: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """
    Real Incoming Telephone Call Webhook for Exotel / Twilio.
    - Respects Phone AI Activate toggle strictly (if OFF -> bypass/hangup, zero AI cost).
    - Supports initial greeting + continuous conversational turns via SpeechResult or Digits.
    """
    raw_body = await request.body()
    sig = x_exotel_signature or x_agrotech_signature
    if not verify_webhook_signature(raw_body, sig):
        record_telephony_error(db, "/ivr/exotel/incoming", "Invalid webhook signature", "INVALID_SIGNATURE")
        raise HTTPException(status_code=403, detail="Invalid webhook signature.")

    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        payload = json.loads(raw_body.decode("utf-8") or "{}")
    else:
        form_data = await request.form()
        payload = dict(form_data)

    call_sid = str(payload.get("CallSid") or payload.get("call_sid") or f"exo-{uuid.uuid4().hex[:12]}")
    caller_from = payload.get("From") or payload.get("caller") or payload.get("CallFrom")
    speech_in = payload.get("SpeechResult") or payload.get("transcript") or payload.get("query")
    digit_in = payload.get("Digits") or payload.get("digit")
    req_state = payload.get("State") or payload.get("FromState")
    req_dist = payload.get("District") or payload.get("FromCity")
    consent = str(payload.get("Consent", "true")).lower() != "false"
    wants_xml = "application/json" not in content_type

    admin_w = get_or_create_admin_wallet(db)

    # Critical guard: If Activate button is OFF -> DO NOT run AI or consume any credits!
    if not admin_w.phone_ai_active:
        msg = "Kisan Voice AI auto-answer is currently INACTIVE. No AI credits consumed."
        if wants_xml:
            return Response(
                content='<?xml version="1.0" encoding="UTF-8"?><Response><Hangup/></Response>',
                media_type="application/xml",
            )
        return {"handled_by_ai": False, "active": False, "call_sid": call_sid, "message": msg}

    # Find or create real incoming call record
    rec = db.query(TelephonyCallRecord).filter(TelephonyCallRecord.external_call_sid == call_sid).first()
    if not rec:
        region = resolve_region(req_state or admin_w.default_state, req_dist or admin_w.default_district, admin_w.default_lang)
        rec = TelephonyCallRecord(
            external_call_sid=call_sid,
            provider=os.getenv("TELEPHONY_PROVIDER", "exotel"),
            caller_masked=mask_phone_number(str(caller_from) if caller_from else None),
            consent_granted=consent,
            state_name=region["state"],
            district=region["district"],
            detected_lang=region["active_lang"],
            speech_locale=region["speech_locale"],
            call_status="in-progress",
            booking_ref=_generate_booking_ref(),
            transcript_json="[]",
        )
        admin_w.total_incoming_calls += 1
        db.add(rec)
        db.commit()
        db.refresh(rec)

    try:
        hist: List[Dict[str, Any]] = json.loads(rec.transcript_json or "[]")
    except Exception:
        hist = []

    if not speech_in and not digit_in:
        # First pickup -> greet caller immediately in configured regional language!
        region = resolve_region(rec.state_name, rec.district, rec.detected_lang)
        disp, spk = get_welcome_prompt(region, admin_w.monthly_budget_rs, rec.booking_ref)
        hist.append({
            "sender": "ivr",
            "text": disp,
            "lang": region["active_lang"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        rec.transcript_json = json.dumps(hist, ensure_ascii=False)
        db.commit()
        say_text = spk
        speech_locale = region["speech_locale"]
        detected_lang = region["active_lang"]
        should_end = False
    else:
        turn_out = process_ivr_turn(
            state_name=rec.state_name,
            district=rec.district,
            active_lang=rec.detected_lang,
            booking_ref=rec.booking_ref,
            balance_rs=admin_w.monthly_budget_rs,
            digit=str(digit_in) if digit_in else None,
            transcript=str(speech_in) if speech_in else None,
            conversation_history=hist,
        )
        hist.append({
            "sender": "caller",
            "text": str(speech_in or f"[DTMF {digit_in}]"),
            "lang": turn_out["detected_lang"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        hist.append({
            "sender": "ivr",
            "text": turn_out["reply"],
            "lang": turn_out["detected_lang"],
            "intent": turn_out["intent"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        rec.detected_lang = turn_out["detected_lang"]
        rec.speech_locale = turn_out["speech_locale"]
        rec.transcript_json = json.dumps(hist, ensure_ascii=False)
        if turn_out["should_end"]:
            rec.call_status = "completed"
            rec.ended_at = datetime.now(timezone.utc)
        db.commit()
        say_text = turn_out["speakable_reply"]
        speech_locale = turn_out["speech_locale"]
        detected_lang = turn_out["detected_lang"]
        should_end = turn_out["should_end"]

    if wants_xml:
        safe_say = html.escape(say_text)
        safe_loc = html.escape(speech_locale)
        if should_end:
            xml_body = f'<?xml version="1.0" encoding="UTF-8"?><Response><Say language="{safe_loc}">{safe_say}</Say><Hangup/></Response>'
        else:
            xml_body = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                f'<Response><Gather input="speech dtmf" language="{safe_loc}" speechTimeout="auto" action="/api/v1/ivr/exotel/incoming" method="POST">'
                f'<Say language="{safe_loc}">{safe_say}</Say>'
                f'</Gather></Response>'
            )
        return Response(content=xml_body, media_type="application/xml")

    return {
        "handled_by_ai": True,
        "call_sid": rec.external_call_sid,
        "booking_ref": rec.booking_ref,
        "detected_lang": detected_lang,
        "speech_locale": speech_locale,
        "speech_text": say_text,
        "should_end": should_end,
    }


@router.post("/exotel/tool")
async def exotel_voice_agent_tool(
    req: ExotelToolRequest,
    raw_request: Request,
    x_exotel_signature: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """
    AI Tool-Calling Webhook for Exotel Voice Agents (e.g., RAITANNA v1 -> Webhooks).
    Allows Exotel Voicebot to query AgroTech crop ML, live weather, CIBRC pesticides,
    fertilizer schedule, and ICAR RAG in real time.
    """
    raw_body = await raw_request.body()
    if not verify_webhook_signature(raw_body, x_exotel_signature):
        record_telephony_error(db, "/ivr/exotel/tool", "Invalid tool webhook signature", "INVALID_SIGNATURE")
        raise HTTPException(status_code=403, detail="Invalid webhook signature.")

    admin_w = get_or_create_admin_wallet(db)
    if not admin_w.phone_ai_active:
        return {
            "ok": False,
            "active": False,
            "message": "Kisan Voice Phone AI is currently DEACTIVATED in the AgroTech dashboard.",
        }

    out = execute_agriculture_tool(
        req.tool_name,
        {
            "state": req.state or admin_w.default_state,
            "district": req.district or admin_w.default_district,
            "lang": req.lang or admin_w.default_lang,
            "query": req.query,
            "crop": req.crop,
            "season": req.season,
            "condition": req.condition,
        },
    )

    # Optionally attach tool call to TelephonyCallRecord
    if req.call_sid:
        rec = db.query(TelephonyCallRecord).filter(TelephonyCallRecord.external_call_sid == req.call_sid).first()
        if not rec:
            rec = TelephonyCallRecord(
                external_call_sid=req.call_sid,
                provider="exotel_voice_agent",
                caller_masked="Exotel-Caller",
                state_name=out["state"],
                district=out["district"],
                detected_lang=out["language"],
                speech_locale=out["speech_locale"],
                call_status="in-progress",
                booking_ref=_generate_booking_ref(),
            )
            admin_w.total_incoming_calls += 1
            db.add(rec)
        try:
            hist = json.loads(rec.transcript_json or "[]")
        except Exception:
            hist = []
        if req.query:
            hist.append({"sender": "caller", "text": req.query, "lang": out["language"]})
        hist.append({"sender": "ivr", "text": out["answer"], "tool": out["tool"], "lang": out["language"]})
        rec.transcript_json = json.dumps(hist, ensure_ascii=False)
        db.commit()

    return out


@router.post("/exotel/status")
async def exotel_call_status_callback(
    request: Request,
    x_exotel_signature: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """
    Exotel / Twilio Call Completion Status Callback.
    Finalizes real call duration and updates Owner-Funded expenditure idempotently (no double billing).
    """
    raw_body = await request.body()
    if not verify_webhook_signature(raw_body, x_exotel_signature):
        record_telephony_error(db, "/ivr/exotel/status", "Invalid status signature", "INVALID_SIGNATURE")
        raise HTTPException(status_code=403, detail="Invalid webhook signature.")

    content_type = (request.headers.get("content-type") or "").lower()
    if "application/json" in content_type:
        payload = json.loads(raw_body.decode("utf-8") or "{}")
    else:
        payload = dict(await request.form())

    call_sid = str(payload.get("CallSid") or payload.get("call_sid") or "")
    status_val = str(payload.get("Status") or payload.get("CallStatus") or "completed").lower()
    dur_raw = payload.get("Duration") or payload.get("CallDuration") or payload.get("RecordingDuration") or 0
    try:
        duration_sec = max(0, int(float(dur_raw)))
    except Exception:
        duration_sec = 0

    rec = db.query(TelephonyCallRecord).filter(TelephonyCallRecord.external_call_sid == call_sid).first()
    if not rec:
        return {"ok": True, "call_sid": call_sid, "ignored": "CallSid not handled by AI (standby mode)"}

    rec.call_status = "failed" if "fail" in status_val or "error" in status_val else ("completed" if status_val in ("completed", "busy", "no-answer", "canceled") else status_val)
    if rec.call_status in ("completed", "failed"):
        rec.ended_at = datetime.now(timezone.utc)

    if rec.call_status == "failed":
        err_msg = str(payload.get("ErrorMessage") or f"Call ended with status {status_val}")
        rec.error_message = err_msg
        record_telephony_error(db, "/ivr/exotel/status", err_msg, status_val.upper(), call_sid, rec.provider)

    wallet = bill_telephony_call_idempotent(db, rec, duration_sec)
    return {
        "ok": True,
        "call_sid": rec.external_call_sid,
        "status": rec.call_status,
        "duration_seconds": rec.duration_seconds,
        "total_cost_rs": round(rec.total_cost_rs, 2),
        "owner_total_spent_rs": round(wallet.total_spent_rs, 2),
        "farmer_charged_rs": 0.0,
    }


@router.websocket("/ws/telephony")
async def telephony_realtime_stream(websocket: WebSocket):
    """
    Real-Time Bidirectional Audio Streaming WebSocket for Exotel Voice Streaming
    & Twilio Media Streams. Handles start / media / dtmf / transcript / stop frames
    and caller barge-in interruption, respecting the Phone AI Activate toggle.
    """
    await websocket.accept()
    db = SessionLocal()
    stream_session: Optional[AudioStreamSession] = None
    call_rec: Optional[TelephonyCallRecord] = None
    chunks_count = 0

    try:
        while True:
            raw_msg = await websocket.receive_text()
            data = json.loads(raw_msg)
            event = str(data.get("event") or "").lower()

            if event == "start":
                start_meta = data.get("start") or {}
                call_sid = str(start_meta.get("callSid") or start_meta.get("call_sid") or f"ws-{uuid.uuid4().hex[:10]}")
                custom_params = start_meta.get("customParameters") or {}
                admin_w = get_or_create_admin_wallet(db)

                if not admin_w.phone_ai_active:
                    await websocket.send_json({
                        "event": "stop",
                        "reason": "Phone AI Auto-Answer is INACTIVE. Zero credits consumed.",
                    })
                    await websocket.close(code=1000)
                    return

                st = custom_params.get("state") or admin_w.default_state
                dist = custom_params.get("district") or admin_w.default_district
                lang = custom_params.get("lang") or admin_w.default_lang
                region = resolve_region(st, dist, preferred_lang=lang)

                stream_session = AudioStreamSession(call_sid, region["state"], region["district"])
                stream_session.stream_sid = start_meta.get("streamSid")
                stream_session.active_lang = region["active_lang"]

                call_rec = db.query(TelephonyCallRecord).filter(TelephonyCallRecord.external_call_sid == call_sid).first()
                if not call_rec:
                    call_rec = TelephonyCallRecord(
                        external_call_sid=call_sid,
                        provider=os.getenv("TELEPHONY_PROVIDER", "exotel"),
                        caller_masked=mask_phone_number(custom_params.get("from")),
                        state_name=region["state"],
                        district=region["district"],
                        detected_lang=region["active_lang"],
                        speech_locale=region["speech_locale"],
                        call_status="in-progress",
                        booking_ref=_generate_booking_ref(),
                    )
                    admin_w.total_incoming_calls += 1
                    db.add(call_rec)
                    db.commit()
                    db.refresh(call_rec)

                _, spk = get_welcome_prompt(region, admin_w.monthly_budget_rs, call_rec.booking_ref)
                stream_session.ai_speaking = True
                await websocket.send_json({
                    "event": "assistant_speech",
                    "call_sid": call_sid,
                    "booking_ref": call_rec.booking_ref,
                    "language": region["active_lang"],
                    "speech_locale": region["speech_locale"],
                    "text": spk,
                })

            elif event == "media" and stream_session:
                media = data.get("media") or {}
                res = stream_session.ingest_media_payload(
                    media.get("payload", ""),
                    encoding=media.get("encoding", "pcm16"),
                )
                chunks_count += 1
                if res.get("barge_in"):
                    await websocket.send_json({"event": "clear", "streamSid": stream_session.stream_sid})

            elif event in ("transcript", "dtmf") and stream_session and call_rec:
                admin_w = get_or_create_admin_wallet(db)
                try:
                    hist = json.loads(call_rec.transcript_json or "[]")
                except Exception:
                    hist = []

                turn_out = process_ivr_turn(
                    state_name=call_rec.state_name,
                    district=call_rec.district,
                    active_lang=call_rec.detected_lang,
                    booking_ref=call_rec.booking_ref,
                    balance_rs=admin_w.monthly_budget_rs,
                    digit=(data.get("dtmf") or {}).get("digit") if event == "dtmf" else None,
                    transcript=data.get("text") if event == "transcript" else None,
                    conversation_history=hist,
                )
                hist.append({"sender": "caller", "text": data.get("text") or f"[DTMF]", "lang": turn_out["detected_lang"]})
                hist.append({"sender": "ivr", "text": turn_out["reply"], "lang": turn_out["detected_lang"]})
                call_rec.detected_lang = turn_out["detected_lang"]
                call_rec.speech_locale = turn_out["speech_locale"]
                call_rec.transcript_json = json.dumps(hist, ensure_ascii=False)
                db.commit()

                stream_session.ai_speaking = True
                await websocket.send_json({
                    "event": "assistant_speech",
                    "call_sid": call_rec.external_call_sid,
                    "language": turn_out["detected_lang"],
                    "speech_locale": turn_out["speech_locale"],
                    "text": turn_out["speakable_reply"],
                    "display_text": turn_out["reply"],
                    "should_end": turn_out["should_end"],
                })
                if turn_out["should_end"]:
                    break

            elif event == "stop":
                break
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        if call_rec:
            record_telephony_error(db, "/ivr/ws/telephony", str(exc), "WS_ERROR", call_rec.external_call_sid)
    finally:
        if call_rec:
            est_secs = max(call_rec.duration_seconds, max(1, chunks_count // 10))
            call_rec.call_status = "completed"
            call_rec.ended_at = datetime.now(timezone.utc)
            bill_telephony_call_idempotent(db, call_rec, est_secs)
        db.close()


# ── Admin-Only Usage & Expenditure Endpoints ──────────────────────────────────

@router.get("/admin/usage", dependencies=[Depends(_verify_admin_key)])
async def get_admin_usage(db: Session = Depends(get_db)):
    """Admin-only expenditure, call count, daily/monthly cost breakdown, and error logs."""
    out = get_admin_expenditure_summary(db)
    out["provider_status"] = get_telephony_config_status()
    return out


@router.post("/admin/budget", dependencies=[Depends(_verify_admin_key)])
async def update_admin_budget(req: AdminBudgetUpdateRequest, db: Session = Depends(get_db)):
    """Admin-only configuration for monthly budget limit and spending alert threshold."""
    w = get_or_create_admin_wallet(db)
    if req.monthly_budget_rs is not None:
        w.monthly_budget_rs = float(req.monthly_budget_rs)
    if req.alert_threshold_pct is not None:
        w.alert_threshold_pct = float(req.alert_threshold_pct)
    if req.telephony_rate_per_min_rs is not None:
        w.telephony_rate_per_min_rs = float(req.telephony_rate_per_min_rs)
    if req.ai_rate_per_min_rs is not None:
        w.ai_rate_per_min_rs = float(req.ai_rate_per_min_rs)
    db.commit()
    return get_admin_expenditure_summary(db)


# ── Backwards-Compatible Terminal CLI & Standard Webhook Endpoints ────────────

@router.get("/wallet")
async def get_ivr_wallet(wallet_id: str = "default_farmer", db: Session = Depends(get_db)):
    w = _get_or_create_wallet(db, wallet_id)
    return _wallet_dict(w)


@router.post("/wallet/recharge")
async def recharge_ivr_wallet(req: RechargeRequest, db: Session = Depends(get_db)):
    w = _get_or_create_wallet(db, req.wallet_id)
    if req.custom_rupees is not None:
        add_credits = float(req.custom_rupees)
        pack_label = f"Owner Budget Top-Up (Rs {add_credits:.0f})"
    else:
        pack = CREDIT_PACKS.get(req.pack_id or "pack_100")
        if not pack:
            raise HTTPException(status_code=422, detail=f"Invalid pack_id: {req.pack_id}")
        add_credits = float(pack["credits_rs"])
        pack_label = pack["label"]

    w.balance_rupees = round(w.balance_rupees + add_credits, 2)
    db.commit()
    db.refresh(w)
    out = _wallet_dict(w)
    out["recharged_credits_rs"] = add_credits
    out["pack_applied"] = pack_label
    return out


@router.post("/call/start")
async def start_ivr_call(req: CallStartRequest, db: Session = Depends(get_db)):
    w = _get_or_create_wallet(db, req.wallet_id)
    region = resolve_region(req.state_name, req.district, preferred_lang=req.preferred_lang)
    booking_ref = _generate_booking_ref()
    disp, spk = get_welcome_prompt(region, w.balance_rupees, booking_ref)

    transcript = [{
        "sender": "ivr",
        "text": disp,
        "lang": region["active_lang"],
        "speech_locale": region["speech_locale"],
        "stage": "MAIN_MENU",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }]

    sess = VoiceCallSession(
        call_id=str(uuid.uuid4()),
        wallet_id=w.wallet_id,
        booking_ref=booking_ref,
        state_name=region["state"],
        district=region["district"],
        detected_lang=region["active_lang"],
        speech_locale=region["speech_locale"],
        channel=req.channel,
        ivr_stage="MAIN_MENU",
        status="active",
        transcript_json=json.dumps(transcript, ensure_ascii=False),
    )
    w.total_calls += 1
    db.add(sess)
    db.commit()
    db.refresh(sess)

    return {
        "call_id": sess.call_id,
        "booking_ref": sess.booking_ref,
        "status": sess.status,
        "region": region,
        "reply": disp,
        "speakable_reply": spk,
        "detected_lang": region["active_lang"],
        "speech_locale": region["speech_locale"],
        "dtmf_menu": DTMF_MENU_LABELS,
        "wallet": _wallet_dict(w),
    }


@router.post("/call/turn")
async def process_call_turn(req: CallTurnRequest, db: Session = Depends(get_db)):
    sess = db.query(VoiceCallSession).filter(VoiceCallSession.call_id == req.call_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Voice call session not found.")
    if sess.status != "active":
        raise HTTPException(status_code=400, detail=f"Call session already {sess.status}.")

    w = _get_or_create_wallet(db, sess.wallet_id)
    try:
        hist = json.loads(sess.transcript_json or "[]")
    except Exception:
        hist = []

    turn_out = process_ivr_turn(
        state_name=sess.state_name,
        district=sess.district,
        active_lang=sess.detected_lang,
        booking_ref=sess.booking_ref,
        balance_rs=w.balance_rupees,
        digit=req.digit,
        transcript=req.transcript,
        conversation_history=hist,
    )

    elapsed = max(0, int(req.elapsed_seconds))
    mins_used = elapsed / 60.0
    cost_rs = round(mins_used * max(w.rate_per_minute_rs, 0.01), 4)
    deducted = min(w.balance_rupees, cost_rs)
    w.balance_rupees = round(max(0.0, w.balance_rupees - deducted), 4)
    w.total_minutes_used = round(w.total_minutes_used + mins_used, 4)

    sess.duration_seconds += elapsed
    sess.credits_deducted_rs = round(sess.credits_deducted_rs + deducted, 4)
    sess.detected_lang = turn_out["detected_lang"]
    sess.speech_locale = turn_out["speech_locale"]
    sess.ivr_stage = turn_out["ivr_stage"]

    if req.digit or req.transcript:
        hist.append({
            "sender": "caller",
            "digit": req.digit,
            "text": req.transcript or f"[DTMF {req.digit}]",
            "lang": turn_out["detected_lang"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    hist.append({
        "sender": "ivr",
        "text": turn_out["reply"],
        "lang": turn_out["detected_lang"],
        "speech_locale": turn_out["speech_locale"],
        "intent": turn_out["intent"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    sess.transcript_json = json.dumps(hist, ensure_ascii=False)

    if turn_out["should_end"]:
        sess.status = "completed"
        sess.ended_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(sess)
    db.refresh(w)

    return {
        "call_id": sess.call_id,
        "booking_ref": sess.booking_ref,
        "status": sess.status,
        "reply": turn_out["reply"],
        "speakable_reply": turn_out["speakable_reply"],
        "detected_lang": turn_out["detected_lang"],
        "language_name": LANGUAGE_PROFILES.get(turn_out["detected_lang"], {}).get("name", "Regional"),
        "speech_locale": turn_out["speech_locale"],
        "ivr_stage": turn_out["ivr_stage"],
        "should_end": turn_out["should_end"],
        "intent": turn_out["intent"],
        "sources": turn_out["sources"],
        "region": turn_out["region"],
        "duration_seconds": sess.duration_seconds,
        "credits_deducted_rs": round(sess.credits_deducted_rs, 2),
        "wallet": _wallet_dict(w),
    }


@router.post("/call/end")
async def end_ivr_call(req: CallEndRequest, db: Session = Depends(get_db)):
    sess = db.query(VoiceCallSession).filter(VoiceCallSession.call_id == req.call_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Call session not found.")
    w = _get_or_create_wallet(db, sess.wallet_id)

    if req.total_duration_seconds is not None and req.total_duration_seconds > sess.duration_seconds:
        extra_secs = req.total_duration_seconds - sess.duration_seconds
        extra_mins = extra_secs / 60.0
        extra_cost = round(extra_mins * max(w.rate_per_minute_rs, 0.01), 4)
        deducted = min(w.balance_rupees, extra_cost)
        w.balance_rupees = round(max(0.0, w.balance_rupees - deducted), 4)
        w.total_minutes_used = round(w.total_minutes_used + extra_mins, 4)
        sess.duration_seconds = req.total_duration_seconds
        sess.credits_deducted_rs = round(sess.credits_deducted_rs + deducted, 4)

    if sess.status == "active":
        sess.status = "completed"
        sess.ended_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(sess)
        db.refresh(w)

    return {
        "call_id": sess.call_id,
        "booking_ref": sess.booking_ref,
        "status": sess.status,
        "state": sess.state_name,
        "district": sess.district,
        "detected_lang": sess.detected_lang,
        "duration_seconds": sess.duration_seconds,
        "minutes_billed": round(sess.duration_seconds / 60.0, 2),
        "credits_deducted_rs": round(sess.credits_deducted_rs, 2),
        "wallet": _wallet_dict(w),
    }


@router.get("/calls")
async def list_ivr_calls(wallet_id: Optional[str] = None, limit: int = 20, db: Session = Depends(get_db)):
    q = db.query(VoiceCallSession)
    if wallet_id:
        q = q.filter(VoiceCallSession.wallet_id == wallet_id)
    rows = q.order_by(VoiceCallSession.started_at.desc()).limit(max(1, min(limit, 50))).all()
    return {
        "calls": [
            {
                "call_id": r.call_id,
                "booking_ref": r.booking_ref,
                "state": r.state_name,
                "district": r.district,
                "detected_lang": r.detected_lang,
                "speech_locale": r.speech_locale,
                "channel": r.channel,
                "duration_seconds": r.duration_seconds,
                "credits_deducted_rs": round(r.credits_deducted_rs, 2),
                "status": r.status,
                "started_at": r.started_at.isoformat() if r.started_at else None,
            }
            for r in rows
        ]
    }


@router.post("/webhook")
async def twilio_exotel_twiml_webhook(
    Digits: Optional[str] = Form(default=None),
    SpeechResult: Optional[str] = Form(default=None),
    CallSid: Optional[str] = Form(default="demo-sip-call"),
    FromState: Optional[str] = Form(default="Karnataka"),
    FromCity: Optional[str] = Form(default="Davanagere"),
    db: Session = Depends(get_db),
):
    """
    Production PSTN / Telephony XML Webhook (Twilio / Exotel).
    Respects Phone AI active toggle or serves direct TwiML when triggered directly.
    """
    admin_w = get_or_create_admin_wallet(db)
    region = resolve_region(FromState, FromCity)
    turn_out = process_ivr_turn(
        state_name=region["state"],
        district=region["district"],
        active_lang=region["active_lang"],
        booking_ref=f"SIP-{(CallSid or '0000')[-6:].upper()}",
        balance_rs=admin_w.monthly_budget_rs,
        digit=Digits,
        transcript=SpeechResult,
    )
    say_text = html.escape(turn_out["speakable_reply"])
    loc = html.escape(turn_out["speech_locale"])
    if turn_out["should_end"]:
        twiml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<Response><Say language="{loc}">{say_text}</Say><Hangup/></Response>'
        )
    else:
        twiml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<Response><Gather input="speech dtmf" language="{loc}" action="/api/v1/ivr/webhook" method="POST">'
            f'<Say language="{loc}">{say_text}</Say>'
            f'</Gather></Response>'
        )
    return Response(content=twiml, media_type="application/xml")
