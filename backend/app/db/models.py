"""
SQLAlchemy ORM Models for Raithanna End-to-End Agriculture Intelligence.
Maintains strict separation between conversation history and request-scoped
image visual analyses via unique image_request_id and message_id.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    district: Mapped[str] = mapped_column(String(80), default="Davanagere")
    preferred_lang: Mapped[str] = mapped_column(String(10), default="kn")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    conversations: Mapped[list["Conversation"]] = relationship(back_populates="user")


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), default="New Agriculture Chat")
    district: Mapped[str] = mapped_column(String(80), default="Davanagere")
    lang: Mapped[str] = mapped_column(String(10), default="kn")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    user: Mapped[Optional["User"]] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at"
    )
    image_analyses: Mapped[list["ImageAnalysis"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="ImageAnalysis.created_at"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), index=True, nullable=False)
    sender: Mapped[str] = mapped_column(String(16), nullable=False)  # 'user' | 'bot'
    text: Mapped[str] = mapped_column(Text, nullable=False)
    intent: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    image_request_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    sources_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class ImageAnalysis(Base):
    __tablename__ = "image_analyses"

    image_request_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    message_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    conversation_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("conversations.id"), index=True, nullable=True)
    feature_mode: Mapped[str] = mapped_column(String(40), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    blur_score: Mapped[float] = mapped_column(Float, default=0.0)
    model_version: Mapped[str] = mapped_column(String(120), default="clip-vit-b32+mobilenetv2-onnx")

    predicted_crop: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    predicted_condition: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    predicted_pest: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    predicted_soil: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    alternatives_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_ood: Mapped[bool] = mapped_column(Boolean, default=False)
    is_blurry: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_result_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    conversation: Mapped[Optional["Conversation"]] = relationship(back_populates="image_analyses")


class SoilReportRecord(Base):
    __tablename__ = "soil_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[Optional[str]] = mapped_column(String(36), index=True, nullable=True)
    district: Mapped[str] = mapped_column(String(80), default="Davanagere")
    filename: Mapped[str] = mapped_column(String(255), default="manual_entry")
    source_type: Mapped[str] = mapped_column(String(32), default="manual")  # manual | pdf | text | image
    ph: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ec: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    oc: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    n: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    p: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    k: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    zn: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fe: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    s: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    b: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendations_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[str] = mapped_column(String(64), index=True)
    endpoint: Mapped[str] = mapped_column(String(128))
    user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    status_code: Mapped[int] = mapped_column(Integer, default=200)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class VoiceCreditWallet(Base):
    """Metered calling credit wallet (default rate: Rs 1.00 = 1.00 minute, e.g. Rs 100 = 100 mins)."""
    __tablename__ = "voice_credit_wallets"

    wallet_id: Mapped[str] = mapped_column(String(80), primary_key=True, default="default_farmer")
    balance_rupees: Mapped[float] = mapped_column(Float, default=100.0)
    rate_per_minute_rs: Mapped[float] = mapped_column(Float, default=1.0)
    total_minutes_used: Mapped[float] = mapped_column(Float, default=0.0)
    total_calls: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class VoiceCallSession(Base):
    """Persisted Kisan IVR voice call session, dialect metadata, transcript, and credit usage."""
    __tablename__ = "voice_call_sessions"

    call_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    wallet_id: Mapped[str] = mapped_column(String(80), default="default_farmer", index=True)
    booking_ref: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    state_name: Mapped[str] = mapped_column(String(80), default="Karnataka")
    district: Mapped[str] = mapped_column(String(80), default="Davanagere")
    detected_lang: Mapped[str] = mapped_column(String(16), default="kn")
    speech_locale: Mapped[str] = mapped_column(String(16), default="kn-IN")
    channel: Mapped[str] = mapped_column(String(24), default="web_ivr")  # web_ivr | terminal_cli | twilio_webhook
    ivr_stage: Mapped[str] = mapped_column(String(32), default="MAIN_MENU")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    credits_deducted_rs: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(24), default="active")  # active | completed
    transcript_json: Mapped[str] = mapped_column(Text, default="[]")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AdminUsageWallet(Base):
    """Owner-funded operating budget & Phone AI activation state (Kisan Voice is 100% free for farmers)."""
    __tablename__ = "admin_usage_wallets"

    wallet_id: Mapped[str] = mapped_column(String(80), primary_key=True, default="owner_admin")
    phone_ai_active: Mapped[bool] = mapped_column(Boolean, default=False)
    default_state: Mapped[str] = mapped_column(String(80), default="Karnataka")
    default_district: Mapped[str] = mapped_column(String(80), default="Haveri")
    default_lang: Mapped[str] = mapped_column(String(16), default="kn")
    monthly_budget_rs: Mapped[float] = mapped_column(Float, default=1000.0)
    telephony_spent_rs: Mapped[float] = mapped_column(Float, default=0.0)
    ai_voice_spent_rs: Mapped[float] = mapped_column(Float, default=0.0)
    total_spent_rs: Mapped[float] = mapped_column(Float, default=0.0)
    total_incoming_calls: Mapped[int] = mapped_column(Integer, default=0)
    total_minutes_used: Mapped[float] = mapped_column(Float, default=0.0)
    telephony_rate_per_min_rs: Mapped[float] = mapped_column(Float, default=0.80)
    ai_rate_per_min_rs: Mapped[float] = mapped_column(Float, default=0.20)
    alert_threshold_pct: Mapped[float] = mapped_column(Float, default=80.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class TelephonyCallRecord(Base):
    """Real incoming telephony / Exotel / streaming call record with privacy masking and idempotent billing."""
    __tablename__ = "telephony_call_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    external_call_sid: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="exotel")  # exotel | twilio | browser_voice | terminal_cli
    caller_masked: Mapped[str] = mapped_column(String(40), default="Anonymous")
    consent_granted: Mapped[bool] = mapped_column(Boolean, default=True)
    state_name: Mapped[str] = mapped_column(String(80), default="Karnataka")
    district: Mapped[str] = mapped_column(String(80), default="Davanagere")
    detected_lang: Mapped[str] = mapped_column(String(16), default="kn")
    speech_locale: Mapped[str] = mapped_column(String(16), default="kn-IN")
    call_status: Mapped[str] = mapped_column(String(24), default="in-progress")  # ringing | in-progress | completed | failed
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    telephony_cost_rs: Mapped[float] = mapped_column(Float, default=0.0)
    ai_cost_rs: Mapped[float] = mapped_column(Float, default=0.0)
    total_cost_rs: Mapped[float] = mapped_column(Float, default=0.0)
    billed_once: Mapped[bool] = mapped_column(Boolean, default=False)
    booking_ref: Mapped[str] = mapped_column(String(40), index=True)
    transcript_json: Mapped[str] = mapped_column(Text, default="[]")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class TelephonyErrorLog(Base):
    """Provider webhook / audio streaming error log for Admin diagnostics."""
    __tablename__ = "telephony_error_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_call_sid: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(32), default="exotel")
    endpoint: Mapped[str] = mapped_column(String(128))
    error_code: Mapped[str] = mapped_column(String(64), default="UNKNOWN")
    error_message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
