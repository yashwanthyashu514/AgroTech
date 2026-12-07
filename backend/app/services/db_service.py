"""
Database persistence service for Raithanna conversations, messages,
request-scoped image analyses, soil reports, and user accounts.
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.db.database import SessionLocal
from backend.app.db.models import (
    AuditLog,
    Conversation,
    ImageAnalysis,
    Message,
    SoilReportRecord,
    User,
)

logger = logging.getLogger(__name__)


def ensure_conversation(
    db: Session,
    conversation_id: Optional[str],
    district: str = "Davanagere",
    lang: str = "kn",
    title: str = "Raithanna Chat",
    user_id: Optional[str] = None,
) -> Conversation:
    cid = (conversation_id or "").strip() or str(uuid.uuid4())
    conv = db.query(Conversation).filter(Conversation.id == cid).first()
    if conv is None:
        conv = Conversation(
            id=cid,
            user_id=user_id,
            title=title[:180],
            district=district,
            lang=lang,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
    return conv


def save_chat_turn(
    conversation_id: Optional[str],
    user_text: str,
    bot_text: str,
    intent: str,
    district: str = "Davanagere",
    lang: str = "kn",
    user_message_id: Optional[str] = None,
    bot_message_id: Optional[str] = None,
    image_request_id: Optional[str] = None,
    sources: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    db = SessionLocal()
    try:
        conv = ensure_conversation(
            db,
            conversation_id=conversation_id,
            district=district,
            lang=lang,
            title=user_text[:80] if user_text else "Raithanna Chat",
        )
        u_id = user_message_id or str(uuid.uuid4())
        b_id = bot_message_id or str(uuid.uuid4())

        if user_text:
            db.add(
                Message(
                    id=u_id,
                    conversation_id=conv.id,
                    sender="user",
                    text=user_text,
                    image_request_id=image_request_id,
                )
            )
        db.add(
            Message(
                id=b_id,
                conversation_id=conv.id,
                sender="bot",
                text=bot_text,
                intent=intent,
                image_request_id=image_request_id,
                sources_json=json.dumps(sources or [], ensure_ascii=False),
                metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
            )
        )
        conv.updated_at = datetime.now(timezone.utc)
        db.commit()
        return {"conversation_id": conv.id, "user_message_id": u_id, "bot_message_id": b_id}
    except Exception as exc:
        db.rollback()
        logger.warning("save_chat_turn error: %s", exc)
        return {
            "conversation_id": conversation_id or str(uuid.uuid4()),
            "user_message_id": user_message_id or str(uuid.uuid4()),
            "bot_message_id": bot_message_id or str(uuid.uuid4()),
        }
    finally:
        db.close()


def save_image_analysis_record(
    conversation_id: Optional[str],
    diag: Dict[str, Any],
    filename: str,
    feature_mode: str,
    district: str = "Davanagere",
    lang: str = "kn",
) -> str:
    db = SessionLocal()
    try:
        conv = ensure_conversation(
            db,
            conversation_id=conversation_id,
            district=district,
            lang=lang,
            title=f"Photo: {filename[:50]}",
        )
        req_id = diag.get("image_request_id") or str(uuid.uuid4())
        msg_id = diag.get("message_id") or str(uuid.uuid4())
        qual = diag.get("quality") or {}

        rec = ImageAnalysis(
            image_request_id=req_id,
            message_id=msg_id,
            conversation_id=conv.id,
            feature_mode=feature_mode or diag.get("feature_mode", "identify_plant"),
            filename=filename,
            image_sha256=diag.get("image_sha256", ""),
            width=int(qual.get("width", 0)),
            height=int(qual.get("height", 0)),
            blur_score=float(qual.get("blur_score", 0.0)),
            model_version=diag.get("model_version", "clip-vit-b32+plantvillage-onnx"),
            predicted_crop=diag.get("crop_key"),
            predicted_condition=diag.get("condition_key"),
            predicted_pest=diag.get("pest_key"),
            predicted_soil=diag.get("soil_key"),
            confidence=float(diag.get("confidence_pct", 0.0)),
            alternatives_json=json.dumps(diag.get("alternatives", []), ensure_ascii=False),
            is_ood=bool(diag.get("is_ood", False)),
            is_blurry=bool(diag.get("is_blurry", False)),
            raw_result_json=json.dumps(diag, ensure_ascii=False, default=str),
        )
        db.add(rec)
        db.commit()
        return conv.id
    except Exception as exc:
        db.rollback()
        logger.warning("save_image_analysis_record error: %s", exc)
        return conversation_id or str(uuid.uuid4())
    finally:
        db.close()


def get_latest_image_analysis(
    conversation_id: Optional[str],
    image_request_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    if not conversation_id and not image_request_id:
        return None
    db = SessionLocal()
    try:
        q = db.query(ImageAnalysis)
        if image_request_id:
            rec = q.filter(ImageAnalysis.image_request_id == image_request_id).first()
        else:
            rec = (
                q.filter(ImageAnalysis.conversation_id == conversation_id)
                .order_by(ImageAnalysis.created_at.desc())
                .first()
            )
        if rec is None:
            return None
        return {
            "image_request_id": rec.image_request_id,
            "message_id": rec.message_id,
            "feature_mode": rec.feature_mode,
            "filename": rec.filename,
            "predicted_crop": rec.predicted_crop,
            "predicted_condition": rec.predicted_condition,
            "predicted_pest": rec.predicted_pest,
            "predicted_soil": rec.predicted_soil,
            "confidence": rec.confidence,
        }
    finally:
        db.close()


def save_soil_report_record(
    conversation_id: Optional[str],
    district: str,
    report: Dict[str, Any],
) -> str:
    db = SessionLocal()
    try:
        m = report.get("metrics") or {}
        rec = SoilReportRecord(
            conversation_id=conversation_id,
            district=district,
            filename=report.get("filename", "soil_report"),
            source_type=report.get("source_type", "manual"),
            ph=m.get("ph"),
            ec=m.get("ec"),
            oc=m.get("oc"),
            n=m.get("n"),
            p=m.get("p"),
            k=m.get("k"),
            zn=m.get("zn"),
            fe=m.get("fe"),
            s=m.get("s"),
            b=m.get("b"),
            recommendations_json=json.dumps(report.get("fertilizer_plan", {}), ensure_ascii=False),
        )
        db.add(rec)
        db.commit()
        return rec.id
    except Exception as exc:
        db.rollback()
        logger.warning("save_soil_report_record error: %s", exc)
        return str(uuid.uuid4())
    finally:
        db.close()
