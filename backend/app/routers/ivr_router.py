"""
Kisan Voice IVR & Multilingual Call Agent API Router.
Mounted at /api/v1/ivr/*
Provides:
  - /api/v1/ivr/regions
  - /api/v1/ivr/wallet & /api/v1/ivr/wallet/recharge
  - /api/v1/ivr/call/start, /turn, /end, /calls
  - /api/v1/ivr/webhook (Twilio / Exotel TwiML XML endpoint)
"""
from __future__ import annotations

import html
import json
import math
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import VoiceCallSession, VoiceCreditWallet
from backend.app.services.ivr_agent import (
    DTMF_MENU_LABELS,
    LANGUAGE_PROFILES,
    STATE_LANGUAGE_REGISTRY,
    _generate_booking_ref,
    get_welcome_prompt,
    process_ivr_turn,
    resolve_region,
)

router = APIRouter(prefix="/ivr", tags=["Kisan Voice IVR Helpline"])

CREDIT_PACKS = {
    "pack_50": {"label": "Starter Pack", "amount_rs": 50.0, "credits_rs": 50.0, "minutes": 50},
    "pack_100": {"label": "Standard Farmer Pack", "amount_rs": 100.0, "credits_rs": 100.0, "minutes": 100},
    "pack_250": {"label": "Season Value Pack (50 Bonus Min)", "amount_rs": 250.0, "credits_rs": 300.0, "minutes": 300},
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
        "pricing_note": "Simulated local wallet meter: Rs 100 = 100 Minutes (Rs 1/min). Browser & terminal sessions run locally at zero telecom cost.",
        "packs": CREDIT_PACKS,
    }


class RechargeRequest(BaseModel):
    wallet_id: str = "default_farmer"
    pack_id: Optional[str] = "pack_100"
    custom_rupees: Optional[float] = Field(default=None, ge=1, le=10000)


class CallStartRequest(BaseModel):
    wallet_id: str = "default_farmer"
    state_name: Optional[str] = "Karnataka"
    district: Optional[str] = "Davanagere"
    preferred_lang: Optional[str] = None
    channel: str = "web_ivr"  # web_ivr | terminal_cli | twilio_webhook


class CallTurnRequest(BaseModel):
    call_id: str
    digit: Optional[str] = None
    transcript: Optional[str] = None
    elapsed_seconds: int = Field(default=15, ge=0, le=3600)


class CallEndRequest(BaseModel):
    call_id: str
    total_duration_seconds: Optional[int] = Field(default=None, ge=0, le=7200)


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


@router.get("/wallet")
async def get_ivr_wallet(wallet_id: str = "default_farmer", db: Session = Depends(get_db)):
    w = _get_or_create_wallet(db, wallet_id)
    return _wallet_dict(w)


@router.post("/wallet/recharge")
async def recharge_ivr_wallet(req: RechargeRequest, db: Session = Depends(get_db)):
    w = _get_or_create_wallet(db, req.wallet_id)
    if req.custom_rupees is not None:
        add_credits = float(req.custom_rupees)
        pack_label = f"Custom Top-Up (Rs {add_credits:.0f})"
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
    if w.balance_rupees <= 0.0:
        raise HTTPException(
            status_code=402,
            detail="Insufficient call credits (Rs 0.00 remaining). Recharge Rs 100 for 100 minutes first.",
        )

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

    turn_out = process_ivr_turn(
        state_name=sess.state_name,
        district=sess.district,
        active_lang=sess.detected_lang,
        booking_ref=sess.booking_ref,
        balance_rs=w.balance_rupees,
        digit=req.digit,
        transcript=req.transcript,
    )

    # Bill elapsed call time cleanly against wallet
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

    try:
        hist = json.loads(sess.transcript_json or "[]")
    except Exception:
        hist = []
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
    Production PSTN / Telephony Webhook (Twilio / Exotel TwiML XML).
    Handles real mobile phone calls when connected to an Indian toll-free / SIP number.
    """
    w = _get_or_create_wallet(db, "telephony_sip")
    region = resolve_region(FromState, FromCity)
    turn_out = process_ivr_turn(
        state_name=region["state"],
        district=region["district"],
        active_lang=region["active_lang"],
        booking_ref=f"SIP-{(CallSid or '0000')[-6:].upper()}",
        balance_rs=w.balance_rupees,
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
            f'<Response><Gather input="dtmf speech" numDigits="1" language="{loc}" action="/api/v1/ivr/webhook" method="POST">'
            f'<Say language="{loc}">{say_text}</Say>'
            f'</Gather></Response>'
        )
    return Response(content=twiml, media_type="application/xml")
