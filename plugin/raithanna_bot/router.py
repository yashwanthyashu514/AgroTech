"""
FastAPI Router for Raithanna (ರೈತಣ್ಣ) Plugin.
Endpoints for chat, request-scoped photo diagnosis, voice input, real soil-report parsing,
and feature-actions with SQLAlchemy DB persistence & zero context cross-contamination.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel, Field

from backend.app.services.db_service import (
    get_latest_image_analysis,
    save_chat_turn,
    save_image_analysis_record,
    save_soil_report_record,
)
from backend.app.services.soil_report_parser import interpret_soil_report
from plugin.raithanna_bot.config import GREETING_EN, GREETING_KN, QUICK_ACTIONS
from plugin.raithanna_bot.engine import RaithannaEngine
from plugin.raithanna_bot.knowledge_base import MANDI_RATES_DATA, SCHEMES_DATA
from plugin.raithanna_bot.vision_handler import analyze_crop_image
from plugin.raithanna_bot.voice_handler import format_for_speech, process_voice_audio

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Raithanna AI Farmer Assistant"])
engine = RaithannaEngine()


class ChatMessageRequest(BaseModel):
    message: str = Field(..., description="Farmer's message in Kannada, English, or Hindi")
    district: Optional[str] = Field("Davanagere", description="Karnataka district context")
    season: Optional[str] = Field("Kharif", description="Current or upcoming season")
    lang: Optional[str] = Field(None, description="'kn', 'en', or 'hi' override")
    context: Optional[str] = Field(None, description="Optional legacy context tag")
    conversation_id: Optional[str] = Field(None, description="Persistent conversation UUID")
    reference_image_request_id: Optional[str] = Field(None, description="Optional explicit earlier image ID")


class ChatResponse(BaseModel):
    reply: str
    intent: str
    chips: List[str]
    bot_name: str = "ರೈತಣ್ಣ (Raithanna)"
    conversation_id: str
    message_id: str
    sources: List[str] = []


@router.get("/status")
async def plugin_status() -> Dict[str, Any]:
    return {
        "plugin_id": "raithanna",
        "name": "ರೈತಣ್ಣ (Raithanna)",
        "status": "active",
        "capabilities": [
            "text_chat",
            "voice_speech",
            "photo_disease_diagnosis",
            "plant_species_identification",
            "pest_and_beneficial_detection",
            "soil_classification_and_shc_pdf_parser",
            "cibrc_verified_pesticides",
            "icar_uas_rag_knowledge",
            "mandi_rates",
            "govt_schemes",
        ],
        "greeting_kn": GREETING_KN,
        "greeting_en": GREETING_EN,
    }


@router.get("/quick-actions")
async def get_quick_actions() -> Dict[str, Any]:
    return {"actions": QUICK_ACTIONS}


@router.post("/chat", response_model=ChatResponse)
async def chat_message(req: ChatMessageRequest) -> ChatResponse:
    dist = req.district or "Davanagere"
    seas = req.season or "Kharif"
    last_img = get_latest_image_analysis(req.conversation_id, req.reference_image_request_id)
    result = engine.respond(
        message=req.message,
        district=dist,
        season=seas,
        lang_override=req.lang,
        context=req.context,
        last_image_analysis=last_img,
    )
    turn = save_chat_turn(
        conversation_id=req.conversation_id,
        user_text=req.message,
        bot_text=result["reply"],
        intent=result["intent"],
        district=dist,
        lang=req.lang or "kn",
        sources=result.get("sources", []),
    )
    return ChatResponse(
        reply=result["reply"],
        intent=result["intent"],
        chips=result.get("chips", []),
        conversation_id=turn["conversation_id"],
        message_id=turn["bot_message_id"],
        sources=result.get("sources", []),
    )


@router.post("/analyze-photo")
async def analyze_photo(
    file: UploadFile = File(...),
    district: Optional[str] = Form("Davanagere"),
    lang: Optional[str] = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    contents = await file.read()
    filename = file.filename or "crop_photo.jpg"
    req_id = image_request_id or str(uuid.uuid4())
    msg_id = str(uuid.uuid4())
    diag = analyze_crop_image(
        contents,
        filename=filename,
        lang=lang or "kn",
        district=district or "Davanagere",
        image_request_id=req_id,
        message_id=msg_id,
    )
    conv_id = save_image_analysis_record(
        conversation_id=conversation_id,
        diag=diag,
        filename=filename,
        feature_mode=diag.get("feature_mode", "identify_plant"),
        district=district or "Davanagere",
        lang=lang or "kn",
    )
    save_chat_turn(
        conversation_id=conv_id,
        user_text=f"📷 {filename}",
        bot_text=diag.get("reply", ""),
        intent=diag.get("feature_mode", "photo_analysis"),
        district=district or "Davanagere",
        lang=lang or "kn",
        bot_message_id=msg_id,
        image_request_id=req_id,
        sources=diag.get("sources", []),
    )
    image_type = diag.get("image_type", "leaf")
    return {
        "status": diag.get("status", "success"),
        "conversation_id": conv_id,
        "image_request_id": req_id,
        "message_id": msg_id,
        "filename": filename,
        "image_type": image_type,
        "reply": diag.get("reply", ""),
        "diagnosis": diag,
        "intent": "soil_analysis" if image_type == "soil" else "photo_analysis",
        "chips": diag.get("chips", []),
        "sources": diag.get("sources", []),
    }


@router.post("/voice")
async def process_voice(
    file: Optional[UploadFile] = File(None),
    transcript: Optional[str] = Form(None),
    lang: Optional[str] = Form("kn"),
    district: Optional[str] = Form("Davanagere"),
    conversation_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    audio_bytes = await file.read() if file else b""
    fname = file.filename if (file and file.filename) else "audio.webm"
    voice_res = process_voice_audio(
        audio_bytes,
        filename=fname,
        lang=lang or "kn",
        client_transcript=transcript,
    )
    if voice_res["status"] != "success":
        return {
            "status": voice_res["status"],
            "conversation_id": conversation_id or "",
            "transcribed_text": "",
            "reply": voice_res["message"],
            "speakable_reply": format_for_speech(voice_res["message"], lang=lang or "kn"),
            "intent": "voice_fallback",
            "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ"],
        }

    query_text = voice_res["transcribed_text"]
    last_img = get_latest_image_analysis(conversation_id)
    chat_res = engine.respond(
        message=query_text,
        district=district or "Davanagere",
        lang_override=lang,
        last_image_analysis=last_img,
    )
    turn = save_chat_turn(
        conversation_id=conversation_id,
        user_text=query_text,
        bot_text=chat_res["reply"],
        intent=chat_res["intent"],
        district=district or "Davanagere",
        lang=lang or "kn",
        sources=chat_res.get("sources", []),
    )
    return {
        "status": "success",
        "conversation_id": turn["conversation_id"],
        "message_id": turn["bot_message_id"],
        "transcribed_text": query_text,
        "reply": chat_res["reply"],
        "speakable_reply": format_for_speech(chat_res["reply"], lang=lang or "kn"),
        "intent": chat_res["intent"],
        "chips": chat_res.get("chips", []),
        "sources": chat_res.get("sources", []),
    }


@router.post("/upload-file")
async def upload_document_file(
    file: UploadFile = File(...),
    lang: Optional[str] = Form("kn"),
    district: Optional[str] = Form("Davanagere"),
    crop: Optional[str] = Form("maize"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    contents = await file.read()
    filename = file.filename or "document"
    fn_lower = filename.lower()
    lang_n = (lang or "kn").lower()
    dist = district or "Davanagere"

    if any(fn_lower.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp")):
        req_id = image_request_id or str(uuid.uuid4())
        msg_id = str(uuid.uuid4())
        diag = analyze_crop_image(
            contents,
            filename=filename,
            lang=lang_n,
            district=dist,
            image_request_id=req_id,
            message_id=msg_id,
        )
        conv_id = save_image_analysis_record(conversation_id, diag, filename, diag.get("feature_mode", "identify_plant"), dist, lang_n)
        save_chat_turn(conv_id, f"📎 {filename}", diag["reply"], "file_image", dist, lang_n, bot_message_id=msg_id, image_request_id=req_id)
        return {
            "status": diag.get("status", "success"),
            "file_type": "image",
            "conversation_id": conv_id,
            "image_request_id": req_id,
            "message_id": msg_id,
            "filename": filename,
            "reply": diag["reply"],
            "diagnosis": diag,
            "chips": diag.get("chips", []),
            "sources": diag.get("sources", []),
        }

    report = interpret_soil_report(
        file_bytes=contents,
        filename=filename,
        district=dist,
        crop=crop or "maize",
        lang=lang_n,
    )
    report_id = save_soil_report_record(conversation_id, dist, report)
    turn = save_chat_turn(
        conversation_id=conversation_id,
        user_text=f"📎 {filename}",
        bot_text=report["reply"],
        intent="soil_report_document",
        district=dist,
        lang=lang_n,
        sources=report.get("sources", []),
    )
    return {
        "status": report["status"],
        "file_type": "document",
        "conversation_id": turn["conversation_id"],
        "message_id": turn["bot_message_id"],
        "report_id": report_id,
        "filename": filename,
        "reply": report["reply"],
        "metrics": report.get("metrics"),
        "chips": ["ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು", "ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು"],
        "sources": report.get("sources", []),
    }


@router.get("/mandi-rates")
async def get_all_mandi_rates() -> Dict[str, Any]:
    return {"mandi_rates": MANDI_RATES_DATA}


@router.get("/schemes")
async def get_all_schemes() -> Dict[str, Any]:
    return {"schemes": SCHEMES_DATA}


@router.post("/feature-action")
async def execute_feature_action(
    feature_id: str = Form(...),
    file: Optional[UploadFile] = File(None),
    message: Optional[str] = Form(None),
    district: Optional[str] = Form("Davanagere"),
    season: Optional[str] = Form("Kharif"),
    lang: Optional[str] = Form("kn"),
    conversation_id: Optional[str] = Form(None),
    image_request_id: Optional[str] = Form(None),
    crop: Optional[str] = Form("maize"),
    soil_ph: Optional[float] = Form(None),
    soil_n: Optional[float] = Form(None),
    soil_p: Optional[float] = Form(None),
    soil_k: Optional[float] = Form(None),
    soil_ec: Optional[float] = Form(None),
    soil_oc: Optional[float] = Form(None),
) -> Dict[str, Any]:
    lang_n = (lang or "kn").lower()
    dist = district or "Davanagere"
    seas = season or "Kharif"

    # 1. Soil Laboratory Report (Manual values OR uploaded PDF/text file)
    if feature_id == "analyse_soil" and (
        any(v is not None for v in (soil_ph, soil_n, soil_p, soil_k, soil_ec, soil_oc))
        or (file is not None and file.filename and file.filename.lower().endswith((".pdf", ".txt", ".csv", ".json")))
    ):
        file_bytes = await file.read() if (file and file.filename) else None
        fname = file.filename if (file and file.filename) else "manual_soil_health_card"
        report = interpret_soil_report(
            file_bytes=file_bytes,
            filename=fname,
            manual_values={"ph": soil_ph, "ec": soil_ec, "oc": soil_oc, "n": soil_n, "p": soil_p, "k": soil_k},
            district=dist,
            crop=crop or "maize",
            lang=lang_n,
        )
        report_id = save_soil_report_record(conversation_id, dist, report)
        turn = save_chat_turn(
            conversation_id=conversation_id,
            user_text=f"🧪 Soil Health Card ({fname})",
            bot_text=report["reply"],
            intent="soil_report",
            district=dist,
            lang=lang_n,
            sources=report.get("sources", []),
        )
        return {
            "status": report["status"],
            "feature_id": feature_id,
            "conversation_id": turn["conversation_id"],
            "message_id": turn["bot_message_id"],
            "report_id": report_id,
            "reply": report["reply"],
            "chips": ["ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು", "ಇಂದಿನ ಹವಾಮಾನ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)"],
            "data": report.get("metrics"),
            "sources": report.get("sources", []),
        }

    # 2. Request-Scoped Visual Inference (Strict isolation — NEVER reads chat history)
    if file is not None and file.filename:
        contents = await file.read()
        filename = file.filename or "upload.jpg"
        req_id = image_request_id or str(uuid.uuid4())
        msg_id = str(uuid.uuid4())

        diag = analyze_crop_image(
            contents,
            filename=filename,
            lang=lang_n,
            district=dist,
            user_prompt=message,
            feature_mode=feature_id,
            image_request_id=req_id,
            message_id=msg_id,
        )
        conv_id = save_image_analysis_record(
            conversation_id=conversation_id,
            diag=diag,
            filename=filename,
            feature_mode=feature_id,
            district=dist,
            lang=lang_n,
        )
        save_chat_turn(
            conversation_id=conv_id,
            user_text=f"📷 [{feature_id.upper()}] {filename}",
            bot_text=diag.get("reply", ""),
            intent=feature_id,
            district=dist,
            lang=lang_n,
            bot_message_id=msg_id,
            image_request_id=req_id,
            sources=diag.get("sources", []),
            metadata={"confidence_pct": diag.get("confidence_pct"), "alternatives": diag.get("alternatives")},
        )
        return {
            "status": diag.get("status", "success"),
            "feature_id": feature_id,
            "conversation_id": conv_id,
            "image_request_id": req_id,
            "message_id": msg_id,
            "reply": diag.get("reply", ""),
            "diagnosis": diag,
            "chips": diag.get("chips", ["ರೋಗ ಪತ್ತೆಹಚ್ಚಿ", "ಮಣ್ಣು ವಿಶ್ಲೇಷಣೆ", "ಹವಾಮಾನ ಸಲಹೆ"]),
            "sources": diag.get("sources", []),
        }

    # 3. Live Weather Advice Feature
    if feature_id == "weather_advice":
        query_msg = f"{dist} district weather forecast and farming advice"
        res = engine.respond(message=query_msg, district=dist, season=seas, lang_override=lang_n)
        turn = save_chat_turn(conversation_id, query_msg, res["reply"], res["intent"], dist, lang_n, sources=res.get("sources", []))
        return {
            "status": "success",
            "feature_id": feature_id,
            "conversation_id": turn["conversation_id"],
            "message_id": turn["bot_message_id"],
            "reply": res["reply"],
            "chips": res.get("chips", []),
            "sources": res.get("sources", []),
        }

    # 4. Ask AI Conversational Query
    clean_msg = message or "ಕೃಷಿ ಮಾಹಿತಿ"
    last_img = get_latest_image_analysis(conversation_id)
    res = engine.respond(
        message=clean_msg,
        district=dist,
        season=seas,
        lang_override=lang_n,
        last_image_analysis=last_img,
    )
    turn = save_chat_turn(conversation_id, clean_msg, res["reply"], res["intent"], dist, lang_n, sources=res.get("sources", []))
    return {
        "status": "success",
        "feature_id": feature_id,
        "conversation_id": turn["conversation_id"],
        "message_id": turn["bot_message_id"],
        "reply": res["reply"],
        "chips": res.get("chips", []),
        "sources": res.get("sources", []),
    }
