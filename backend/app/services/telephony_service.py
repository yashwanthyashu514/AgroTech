"""
Production Telephony, Real-Time Audio Streaming & Admin Expenditure Service.
Connects Exotel / Twilio incoming phone calls, Exotel Voice Agent Webhooks,
and real-time WebSocket audio streams to Kisan Voice AI while keeping all
calls 100% FREE for farmers (owner-funded budget tracking in AdminUsageWallet).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy.orm import Session

from backend.app.db.models import AdminUsageWallet, TelephonyCallRecord, TelephonyErrorLog

logger = logging.getLogger(__name__)

_PLACEHOLDERS = {
    "",
    "your_exotel_account_sid",
    "your_exotel_api_key",
    "your_exotel_api_token",
    "change-this-webhook-hmac-secret",
}


def _is_set(val: Optional[str]) -> bool:
    return bool(val and val.strip() and val.strip() not in _PLACEHOLDERS)


def get_telephony_config_status() -> Dict[str, Any]:
    """Return honest live telephony & voice provider configuration status from env vars."""
    provider = (os.getenv("TELEPHONY_PROVIDER", "exotel") or "exotel").strip().lower()
    exotel_sid = os.getenv("EXOTEL_ACCOUNT_SID", "")
    exotel_key = os.getenv("EXOTEL_API_KEY", "")
    exotel_tok = os.getenv("EXOTEL_API_TOKEN", "")
    exotel_sub = os.getenv("EXOTEL_SUBDOMAIN", "api.in.exotel.com").strip() or "api.in.exotel.com"
    exotel_num = os.getenv("EXOTEL_CALLER_ID", "").strip()

    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_tok = os.getenv("TWILIO_AUTH_TOKEN", "")
    twilio_num = os.getenv("TWILIO_PHONE_NUMBER", "").strip()

    sarvam_key = os.getenv("SARVAM_API_KEY", "")

    exotel_creds_ok = _is_set(exotel_sid) and _is_set(exotel_key) and _is_set(exotel_tok)
    exotel_num_ok = _is_set(exotel_num)
    twilio_ok = _is_set(twilio_sid) and _is_set(twilio_tok) and _is_set(twilio_num)
    sarvam_ok = _is_set(sarvam_key)

    public_number = exotel_num if (provider == "exotel" and exotel_num_ok) else (twilio_num if twilio_ok else None)
    fully_live = (provider == "exotel" and exotel_creds_ok and exotel_num_ok) or (provider == "twilio" and twilio_ok)

    if fully_live:
        status_label = f"Connected ({provider.title()})"
    elif exotel_creds_ok:
        status_label = "Credentials Set — Awaiting Exotel Number Provisioning"
    else:
        status_label = "Not Connected (Configure Exotel / Twilio in .env)"

    region_note = "Mumbai India (api.in.exotel.com)" if "in.exotel" in exotel_sub else f"Singapore ({exotel_sub})"

    return {
        "provider": provider,
        "credentials_configured": exotel_creds_ok if provider == "exotel" else twilio_ok,
        "number_provisioned": bool(public_number),
        "public_helpline_number": public_number,
        "telephony_live": fully_live,
        "status_label": status_label,
        "exotel_region": region_note,
        "sarvam_configured": sarvam_ok,
        "websocket_stream_path": "/api/v1/ivr/ws/telephony",
        "exotel_incoming_webhook": "/api/v1/ivr/exotel/incoming",
        "exotel_tool_webhook": "/api/v1/ivr/exotel/tool",
        "exotel_status_callback": "/api/v1/ivr/exotel/status",
    }


def verify_webhook_signature(raw_body: bytes, signature_header: Optional[str]) -> bool:
    """Verify HMAC-SHA256 webhook signature when EXOTEL_WEBHOOK_SECRET is configured."""
    secret = os.getenv("EXOTEL_WEBHOOK_SECRET", "").strip()
    if not _is_set(secret):
        return True  # No custom secret set in local dev mode
    if not signature_header:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), signature_header.strip().lower())


def mask_phone_number(phone: Optional[str]) -> str:
    """Mask caller phone numbers for farmer privacy."""
    if not phone:
        return "Anonymous"
    digits = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
    if len(digits) <= 4:
        return "Caller"
    return f"{digits[:3]}****{digits[-4:]}"


def get_or_create_admin_wallet(db: Session, wallet_id: str = "owner_admin") -> AdminUsageWallet:
    w = db.query(AdminUsageWallet).filter(AdminUsageWallet.wallet_id == wallet_id).first()
    if not w:
        w = AdminUsageWallet(
            wallet_id=wallet_id,
            monthly_budget_rs=float(os.getenv("ADMIN_MONTHLY_BUDGET_RS", "1000.0")),
            telephony_rate_per_min_rs=float(os.getenv("TELEPHONY_RATE_PER_MIN_RS", "0.80")),
            ai_rate_per_min_rs=float(os.getenv("AI_VOICE_RATE_PER_MIN_RS", "0.20")),
            alert_threshold_pct=float(os.getenv("ADMIN_ALERT_THRESHOLD_PCT", "80.0")),
        )
        db.add(w)
        db.commit()
        db.refresh(w)
    return w


def bill_telephony_call_idempotent(
    db: Session,
    record: TelephonyCallRecord,
    duration_seconds: int,
) -> AdminUsageWallet:
    """
    Record owner-funded operating expenditure idempotently (never charges farmers,
    and protects against duplicate Exotel/Twilio callback billing).
    """
    wallet = get_or_create_admin_wallet(db)
    dur = max(0, int(duration_seconds))
    mins = dur / 60.0
    tel_cost = round(mins * wallet.telephony_rate_per_min_rs, 4)
    ai_cost = round(mins * wallet.ai_rate_per_min_rs, 4)
    tot_cost = round(tel_cost + ai_cost, 4)

    if not record.billed_once:
        wallet.telephony_spent_rs = round(wallet.telephony_spent_rs + tel_cost, 4)
        wallet.ai_voice_spent_rs = round(wallet.ai_voice_spent_rs + ai_cost, 4)
        wallet.total_spent_rs = round(wallet.total_spent_rs + tot_cost, 4)
        wallet.total_minutes_used = round(wallet.total_minutes_used + mins, 4)
        record.billed_once = True
    elif dur > record.duration_seconds:
        # Bill only positive delta if call updates duration incrementally
        delta_mins = (dur - record.duration_seconds) / 60.0
        d_tel = round(delta_mins * wallet.telephony_rate_per_min_rs, 4)
        d_ai = round(delta_mins * wallet.ai_rate_per_min_rs, 4)
        wallet.telephony_spent_rs = round(wallet.telephony_spent_rs + d_tel, 4)
        wallet.ai_voice_spent_rs = round(wallet.ai_voice_spent_rs + d_ai, 4)
        wallet.total_spent_rs = round(wallet.total_spent_rs + d_tel + d_ai, 4)
        wallet.total_minutes_used = round(wallet.total_minutes_used + delta_mins, 4)

    record.duration_seconds = max(record.duration_seconds, dur)
    record.telephony_cost_rs = tel_cost
    record.ai_cost_rs = ai_cost
    record.total_cost_rs = tot_cost
    db.commit()
    db.refresh(wallet)
    return wallet


def record_telephony_error(
    db: Session,
    endpoint: str,
    error_message: str,
    error_code: str = "PROVIDER_ERROR",
    external_call_sid: Optional[str] = None,
    provider: str = "exotel",
) -> None:
    try:
        err = TelephonyErrorLog(
            external_call_sid=external_call_sid,
            provider=provider,
            endpoint=endpoint,
            error_code=error_code,
            error_message=error_message[:1500],
        )
        db.add(err)
        db.commit()
    except Exception as exc:
        logger.warning("Could not write TelephonyErrorLog: %s", exc)


def get_admin_expenditure_summary(db: Session) -> Dict[str, Any]:
    """Build complete Admin-only expenditure, usage, budget alert, and error report."""
    w = get_or_create_admin_wallet(db)
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    all_calls = db.query(TelephonyCallRecord).order_by(TelephonyCallRecord.started_at.desc()).all()
    daily_spent = 0.0
    monthly_spent = 0.0
    failed_count = 0
    active_calls = []

    for c in all_calls:
        c_time = c.started_at
        if c_time and c_time.tzinfo is None:
            c_time = c_time.replace(tzinfo=timezone.utc)
        if c_time and c_time >= day_start:
            daily_spent += float(c.total_cost_rs or 0.0)
        if c_time and c_time >= month_start:
            monthly_spent += float(c.total_cost_rs or 0.0)
        if c.call_status == "failed":
            failed_count += 1
        if c.call_status in ("ringing", "in-progress"):
            active_calls.append({
                "call_sid": c.external_call_sid,
                "provider": c.provider,
                "caller": c.caller_masked,
                "district": c.district,
                "state": c.state_name,
                "lang": c.detected_lang,
                "duration_seconds": c.duration_seconds,
                "booking_ref": c.booking_ref,
            })

    total_calls = max(w.total_incoming_calls, len(all_calls))
    cost_per_call = round(w.total_spent_rs / total_calls, 2) if total_calls > 0 else 0.0
    budget = max(w.monthly_budget_rs, 1.0)
    spent_pct = round((monthly_spent / budget) * 100.0, 1)
    alert_active = spent_pct >= w.alert_threshold_pct

    errors = (
        db.query(TelephonyErrorLog)
        .order_by(TelephonyErrorLog.created_at.desc())
        .limit(15)
        .all()
    )

    return {
        "farmer_charge": "Rs 0.00 (100% Free Public Helpline)",
        "total_incoming_calls": total_calls,
        "total_conversation_minutes": round(w.total_minutes_used, 2),
        "telephony_expenditure_rs": round(w.telephony_spent_rs, 2),
        "ai_voice_expenditure_rs": round(w.ai_voice_spent_rs, 2),
        "total_operating_expenditure_rs": round(w.total_spent_rs, 2),
        "monthly_budget_rs": round(w.monthly_budget_rs, 2),
        "remaining_budget_rs": round(max(0.0, w.monthly_budget_rs - monthly_spent), 2),
        "budget_used_pct": spent_pct,
        "alert_threshold_pct": w.alert_threshold_pct,
        "alert_active": alert_active,
        "cost_per_call_rs": cost_per_call,
        "daily_expenditure_rs": round(daily_spent, 2),
        "monthly_expenditure_rs": round(monthly_spent, 2),
        "failed_calls_count": failed_count,
        "active_calls": active_calls,
        "recent_telephony_calls": [
            {
                "call_sid": c.external_call_sid,
                "booking_ref": c.booking_ref,
                "provider": c.provider,
                "caller": c.caller_masked,
                "region": f"{c.district}, {c.state_name}",
                "lang": c.detected_lang,
                "status": c.call_status,
                "duration_seconds": c.duration_seconds,
                "total_cost_rs": round(c.total_cost_rs, 2),
                "started_at": c.started_at.isoformat() if c.started_at else None,
            }
            for c in all_calls[:20]
        ],
        "error_logs": [
            {
                "id": e.id,
                "call_sid": e.external_call_sid,
                "provider": e.provider,
                "endpoint": e.endpoint,
                "error_code": e.error_code,
                "error_message": e.error_message,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in errors
        ],
    }


def _ulaw_to_pcm16(raw: bytes) -> bytes:
    """Decode G.711 mu-law bytes to little-endian 16-bit linear PCM without stdlib audioop (Python 3.13 compatible)."""
    if not raw:
        return b""
    u = np.frombuffer(raw, dtype=np.uint8)
    u = (~u).astype(np.int32)
    sign = np.where((u & 0x80) != 0, -1, 1)
    exponent = (u >> 4) & 0x07
    mantissa = u & 0x0F
    magnitude = (((mantissa << 3) + 0x84) << exponent) - 0x84
    pcm = np.clip(sign * magnitude, -32768, 32767).astype("<i2")
    return pcm.tobytes()


def _pcm16_rms(pcm: bytes) -> int:
    """Compute root-mean-square amplitude of 16-bit little-endian PCM bytes."""
    n = len(pcm) - (len(pcm) % 2)
    if n < 2:
        return 0
    arr = np.frombuffer(pcm[:n], dtype="<i2").astype(np.float64)
    return int(np.sqrt(np.mean(arr * arr)))


class AudioStreamSession:
    """
    Real-time bidirectional telephony audio buffer for Exotel Voice Streaming
    & Twilio Media Streams WebSockets. Handles PCM16 / mu-law framing, RMS energy
    silence/barge-in detection, and conversation state.
    """

    def __init__(self, call_sid: str, state_name: str = "Karnataka", district: str = "Davanagere") -> None:
        self.call_sid = call_sid
        self.stream_sid: Optional[str] = None
        self.state_name = state_name
        self.district = district
        self.active_lang = "kn"
        self.pcm_buffer = bytearray()
        self.silence_frames = 0
        self.ai_speaking = False
        self.total_frames = 0

    def ingest_media_payload(self, b64_payload: str, encoding: str = "pcm16") -> Dict[str, Any]:
        """Decode base64 audio frame, measure RMS energy, and detect caller barge-in or speech."""
        try:
            raw = base64.b64decode(b64_payload)
        except Exception:
            return {"valid": False, "rms": 0, "barge_in": False, "utterance_ready": False}

        if encoding.lower() in ("mulaw", "pcmu", "audio/x-mulaw"):
            try:
                pcm = _ulaw_to_pcm16(raw)
            except Exception:
                pcm = raw
        else:
            pcm = raw

        self.pcm_buffer.extend(pcm)
        self.total_frames += 1

        try:
            rms = _pcm16_rms(pcm)
        except Exception:
            rms = 0

        barge_in = False
        if rms >= 650:
            self.silence_frames = 0
            if self.ai_speaking:
                barge_in = True
                self.ai_speaking = False
        else:
            self.silence_frames += 1

        # Trigger turn after ~0.8s speech followed by ~0.5s pause (approx frame threshold)
        utterance_ready = len(self.pcm_buffer) >= 16000 and self.silence_frames >= 8
        return {
            "valid": True,
            "rms": rms,
            "barge_in": barge_in,
            "utterance_ready": utterance_ready,
            "buffered_bytes": len(self.pcm_buffer),
        }

    def pop_buffered_audio(self) -> bytes:
        data = bytes(self.pcm_buffer)
        self.pcm_buffer.clear()
        self.silence_frames = 0
        return data
