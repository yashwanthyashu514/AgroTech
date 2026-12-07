"""
Phase 16 & 18: Modular REST APIs for AgroTech / Raithanna.
Provides dedicated endpoints for every specialized module:
  - /api/v1/identify-plant
  - /api/v1/detect-disease
  - /api/v1/identify-pest
  - /api/v1/analyse-soil
  - /api/v1/soil-report
  - /api/v1/pesticides/recommend
  - /api/v1/fertilizer/recommend
  - /api/v1/knowledge/search
  - /api/v1/voice/converse
  - /api/v1/conversations/*
  - /api/v1/auth/*
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import jwt
from fastapi import APIRouter, Depends, File, Form, HTTPException, Header, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.db.models import Conversation, ImageAnalysis, Message, User
from backend.app.services.db_service import (
    get_latest_image_analysis,
    save_chat_turn,
    save_image_analysis_record,
    save_soil_report_record,
)
from backend.app.services.fertilizer_engine import compute_fertilizer_recommendation
from backend.app.services.pesticide_engine import validate_and_recommend_pesticide
from backend.app.services.rag_engine import rag_engine
from backend.app.services.soil_report_parser import interpret_soil_report
from plugin.raithanna_bot.engine import RaithannaEngine
from plugin.raithanna_bot.vision_handler import analyze_crop_image
from plugin.raithanna_bot.voice_handler import format_for_speech, process_voice_audio

router = APIRouter(tags=["Raithanna Modular AI APIs"])
_agent = RaithannaEngine()
_JWT_SECRET = os.getenv("JWT_SECRET_KEY", "agrotech-raithanna-dev-secret-2026-change-in-prod")
_JWT_ALG = "HS256"


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_dk = stored.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
        return hmac.compare_digest(dk.hex(), hex_dk)
    except Exception:
        return False


def _make_token(user: User) -> str:
    payload = {
        "sub": user.id,
        "username": user.username,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
    }
    return jwt.encode(payload, _JWT_SECRET, algorithm=_JWT_ALG)


def _get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    try:
        data = jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALG])
        return db.query(User).filter(User.id == data.get("sub")).first()
    except Exception:
        return None


# ── Schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=6, max_length=128)
    phone: Optional[str] = None
    district: str = "Davanagere"
    preferred_lang: str = "kn"


class LoginRequest(BaseModel):
    username: str
    password: str


class PesticideRequest(BaseModel):
    crop: str = Field(..., min_length=2)
    target_condition: str = Field(..., min_length=2)
    lang: str = "en"


class FertilizerRequest(BaseModel):
    crop: str = "maize"
    growth_stage: str = "basal"
    soil_type: str = "red_laterite"
    irrigation: str = "irrigated"
    ph: Optional[float] = None
    n_kg_ha: Optional[float] = None
    p_kg_ha: Optional[float] = None
    k_kg_ha: Optional[float] = None
    oc_pct: Optional[float] = None
    zn_ppm: Optional[float] = None
    fe_ppm: Optional[float] = None
    deficiency_symptom: Optional[str] = None
    district: str = "Davanagere"


class VoiceConverseRequest(BaseModel):
    transcript: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    district: str = "Davanagere"
    season: str = "Kharif"
    lang: str = "kn"


class CreateConversationRequest(BaseModel):
    title: str = "New Agriculture Chat"
    district: str = "Davanagere"
    lang: str = "kn"


# ── Auth Endpoints ────────────────────────────────────────────────────────────

@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(req: RegisterRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    existing = db.query(User).filter(User.username == req.username.strip()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Username already exists")
    u = User(
        username=req.username.strip(),
        phone=req.phone,
        hashed_password=_hash_password(req.password),
        district=req.district,
        preferred_lang=req.preferred_lang,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"access_token": _make_token(u), "token_type": "bearer", "user": {"id": u.id, "username": u.username, "district": u.district}}


@router.post("/auth/login")
def login_user(req: LoginRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    u = db.query(User).filter(User.username == req.username.strip()).first()
    if not u or not _verify_password(req.password, u.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"access_token": _make_token(u), "token_type": "bearer", "user": {"id": u.id, "username": u.username, "district": u.district}}


@router.get("/auth/me")
def get_me(user: Optional[User] = Depends(_get_optional_user)) -> Dict[str, Any]:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return {"id": user.id, "username": user.username, "district": user.district, "preferred_lang": user.preferred_lang}


# ── Vision Endpoints (Strictly Request-Scoped) ────────────────────────────────

async def _run_vision_endpoint(
    file: UploadFile,
    feature_mode: str,
    district: str,
    lang: str,
    conversation_id: Optional[str],
    image_request_id: Optional[str],
) -> Dict[str, Any]:
    contents = await file.read()
    filename = file.filename or "upload.jpg"
    req_id = image_request_id or str(uuid.uuid4())
    msg_id = str(uuid.uuid4())
    diag = analyze_crop_image(
        contents,
        filename=filename,
        lang=lang,
        district=district,
        feature_mode=feature_mode,
        image_request_id=req_id,
        message_id=msg_id,
    )
    conv_id = save_image_analysis_record(
        conversation_id=conversation_id,
        diag=diag,
        filename=filename,
        feature_mode=feature_mode,
        district=district,
        lang=lang,
    )
    save_chat_turn(
        conversation_id=conv_id,
        user_text=f"📷 [{feature_mode.upper()}] {filename}",
        bot_text=diag.get("reply", ""),
        intent=feature_mode,
        district=district,
        lang=lang,
        bot_message_id=msg_id,
        image_request_id=req_id,
        sources=diag.get("sources", []),
        metadata={"confidence_pct": diag.get("confidence_pct"), "model_version": diag.get("model_version")},
    )
    diag["conversation_id"] = conv_id
    return diag


@router.post("/identify-plant")
async def api_identify_plant(
    file: UploadFile = File(...),
    district: str = Form("Davanagere"),
    lang: str = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    return await _run_vision_endpoint(file, "identify_plant", district, lang, conversation_id, image_request_id)


@router.post("/detect-disease")
async def api_detect_disease(
    file: UploadFile = File(...),
    district: str = Form("Davanagere"),
    lang: str = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    return await _run_vision_endpoint(file, "detect_disease", district, lang, conversation_id, image_request_id)


@router.post("/identify-pest")
async def api_identify_pest(
    file: UploadFile = File(...),
    district: str = Form("Davanagere"),
    lang: str = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    return await _run_vision_endpoint(file, "identify_pests", district, lang, conversation_id, image_request_id)


@router.post("/analyse-soil")
async def api_analyse_soil(
    file: UploadFile = File(...),
    district: str = Form("Davanagere"),
    lang: str = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    return await _run_vision_endpoint(file, "analyse_soil", district, lang, conversation_id, image_request_id)


# ── Soil Report Document / Lab Interpretation ─────────────────────────────────

@router.post("/soil-report")
async def api_soil_report(
    file: Optional[UploadFile] = File(None),
    district: str = Form("Davanagere"),
    crop: str = Form("maize"),
    lang: str = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    ph: Optional[float] = Form(None),
    ec: Optional[float] = Form(None),
    oc: Optional[float] = Form(None),
    n: Optional[float] = Form(None),
    p: Optional[float] = Form(None),
    k: Optional[float] = Form(None),
    zn: Optional[float] = Form(None),
    fe: Optional[float] = Form(None),
) -> Dict[str, Any]:
    file_bytes = await file.read() if file else None
    fname = file.filename if (file and file.filename) else "manual_soil_card"
    manual = {"ph": ph, "ec": ec, "oc": oc, "n": n, "p": p, "k": k, "zn": zn, "fe": fe}
    report = interpret_soil_report(
        file_bytes=file_bytes,
        filename=fname,
        manual_values=manual,
        district=district,
        crop=crop,
        lang=lang,
    )
    report_id = save_soil_report_record(conversation_id, district, report)
    turn = save_chat_turn(
        conversation_id=conversation_id,
        user_text=f"🧪 Soil Report ({fname})",
        bot_text=report["reply"],
        intent="soil_report",
        district=district,
        lang=lang,
        sources=report.get("sources", []),
    )
    report["report_id"] = report_id
    report["conversation_id"] = turn["conversation_id"]
    return report


# ── Verified Pesticide, Fertilizer & RAG Endpoints ────────────────────────────

@router.post("/pesticides/recommend")
def api_recommend_pesticide(req: PesticideRequest) -> Dict[str, Any]:
    return validate_and_recommend_pesticide(crop=req.crop, target_condition=req.target_condition, lang=req.lang)


@router.post("/fertilizer/recommend")
def api_recommend_fertilizer(req: FertilizerRequest) -> Dict[str, Any]:
    return compute_fertilizer_recommendation(
        crop=req.crop,
        growth_stage=req.growth_stage,
        soil_type=req.soil_type,
        irrigation=req.irrigation,
        ph=req.ph,
        n_kg_ha=req.n_kg_ha,
        p_kg_ha=req.p_kg_ha,
        k_kg_ha=req.k_kg_ha,
        oc_pct=req.oc_pct,
        zn_ppm=req.zn_ppm,
        fe_ppm=req.fe_ppm,
        deficiency_symptom=req.deficiency_symptom,
        district=req.district,
    )


@router.get("/knowledge/search")
def api_search_knowledge(
    q: str = Query(..., min_length=2),
    top_k: int = Query(3, ge=1, le=10),
) -> Dict[str, Any]:
    hits = rag_engine.search(query=q, top_k=top_k)
    return {"query": q, "total_hits": len(hits), "results": hits}


# ── Continuous Two-Way Voice Conversation Endpoint ────────────────────────────

@router.post("/voice/converse")
def api_voice_converse(req: VoiceConverseRequest) -> Dict[str, Any]:
    v_res = process_voice_audio(b"", lang=req.lang, client_transcript=req.transcript)
    if v_res["status"] != "success":
        raise HTTPException(status_code=400, detail=v_res["message"])

    last_img = get_latest_image_analysis(req.conversation_id)
    ans = _agent.respond(
        message=req.transcript,
        district=req.district,
        season=req.season,
        lang_override=req.lang,
        last_image_analysis=last_img,
    )
    turn = save_chat_turn(
        conversation_id=req.conversation_id,
        user_text=req.transcript,
        bot_text=ans["reply"],
        intent=ans["intent"],
        district=req.district,
        lang=req.lang,
        sources=ans.get("sources", []),
    )
    speakable = format_for_speech(ans["reply"], lang=req.lang)
    return {
        "status": "success",
        "conversation_id": turn["conversation_id"],
        "message_id": turn["bot_message_id"],
        "transcript": req.transcript,
        "reply": ans["reply"],
        "speakable_reply": speakable,
        "intent": ans["intent"],
        "chips": ans.get("chips", []),
        "sources": ans.get("sources", []),
    }


# ── Conversation History Management Endpoints ─────────────────────────────────

@router.get("/conversations")
def list_conversations(limit: int = 25, db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(Conversation).order_by(Conversation.updated_at.desc()).limit(limit).all()
    return {
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "district": c.district,
                "lang": c.lang,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in rows
        ]
    }


@router.post("/conversations")
def create_conversation(req: CreateConversationRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    conv = Conversation(id=str(uuid.uuid4()), title=req.title, district=req.district, lang=req.lang)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"id": conv.id, "title": conv.title, "district": conv.district, "lang": conv.lang}


@router.get("/conversations/{conversation_id}")
def get_conversation_detail(conversation_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
    imgs = db.query(ImageAnalysis).filter(ImageAnalysis.conversation_id == conversation_id).order_by(ImageAnalysis.created_at.asc()).all()
    return {
        "conversation": {"id": conv.id, "title": conv.title, "district": conv.district, "lang": conv.lang},
        "messages": [
            {
                "id": m.id,
                "sender": m.sender,
                "text": m.text,
                "intent": m.intent,
                "image_request_id": m.image_request_id,
                "sources": json.loads(m.sources_json) if m.sources_json else [],
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in msgs
        ],
        "image_analyses": [
            {
                "image_request_id": im.image_request_id,
                "message_id": im.message_id,
                "feature_mode": im.feature_mode,
                "filename": im.filename,
                "predicted_crop": im.predicted_crop,
                "predicted_condition": im.predicted_condition,
                "predicted_pest": im.predicted_pest,
                "predicted_soil": im.predicted_soil,
                "confidence": im.confidence,
                "is_ood": im.is_ood,
                "is_blurry": im.is_blurry,
            }
            for im in imgs
        ],
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"status": "deleted", "conversation_id": conversation_id}
