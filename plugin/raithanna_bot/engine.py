"""
Phase 12 & 14: Central Raitanna (ರೈತಣ್ಣ) Multimodal Agricultural AI Agent.
Coordinates specialized AI & domain engines:
  1. Real ML Weather Forecasting (weather_service)
  2. Real ML Crop & Taluk Soil Recommendation (crop_service + location_service)
  3. Verified CIBRC Pesticide Engine (pesticide_engine)
  4. Verified Nutrient & Fertilizer Engine (fertilizer_engine)
  5. Offline ICAR / UAS RAG Knowledge Engine (rag_engine)
  6. Database Conversation Memory & Saved Image Analysis Lookup (without overriding new images!)

Supports Kannada ('kn'), English ('en'), Hindi ('hi'), and Kanglish.
Preserves scientific names and safety-critical dosage units strictly.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

from plugin.raithanna_bot.knowledge_base import (
    DISEASE_REMEDIES,
    MANDI_RATES_DATA,
    PLANT_DATABASE,
    SCHEMES_DATA,
)


def is_kannada(text: str) -> bool:
    return bool(re.search(r"[\u0C80-\u0CFF]", text))


def is_hindi(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


def detect_language(text: str) -> str:
    if is_kannada(text):
        return "kn"
    if is_hindi(text):
        return "hi"
    kanglish_words = [
        "jola", "bele", "enu", "yava", "neeru", "gobara", "hulu", "batti",
        "bhatta", "ragi", "adike", "mandi", "male", "bima", "kisan", "yojana",
        "tari", "kushki", "nanna", "holadalli", "namaskara", "raitha", "mannu",
    ]
    lower = text.lower()
    if any(re.search(r"\b" + re.escape(w) + r"\b", lower) for w in kanglish_words):
        return "kanglish"
    return "en"


def _detect_crop_mention(text_lower: str) -> Optional[str]:
    aliases = {
        "rice": ["rice", "paddy", "ಭತ್ತ", "ಅಕ್ಕಿ", "धान", "चावल", "bhatta"],
        "maize": ["maize", "corn", "ಮೆಕ್ಕೆಜೋಳ", "ಜೋಳ", "मक्का", "jola"],
        "tomato": ["tomato", "ಟೊಮೆಟೊ", "ಟೊಮ್ಯಾಟೊ", "टमाटर"],
        "chilli": ["chilli", "chili", "pepper", "ಮೆಣಸಿನಕಾಯಿ", "byadagi", "ಬ್ಯಾಡಗಿ", "मिर्च"],
        "okra": ["okra", "ladyfinger", "ladies finger", "bhendi", "bhindi", "ಬೆಂಡೆಕಾಯಿ", "भिंडी"],
        "cotton": ["cotton", "ಹತ್ತಿ", "कपास", "batti"],
        "sugarcane": ["sugarcane", "sugar cane", "ಕಬ್ಬು", "गन्ना", "kabbu"],
        "ragi": ["ragi", "finger millet", "ರಾಗಿ", "रागी"],
        "arecanut": ["arecanut", "areca", "ಅಡಿಕೆ", "सुपारी", "adike"],
        "coconut": ["coconut", "ತೆಂಗು", "ತೆಂಗಿನಕಾಯಿ", "नारियल", "tengu"],
        "wheat": ["wheat", "ಗೋಧಿ", "गेहूं"],
        "brinjal": ["brinjal", "eggplant", "ಬದನೆಕಾಯಿ", "बैंगन"],
        "groundnut": ["groundnut", "peanut", "ಶೇಂಗಾ", "ನೆಲಗಡಲೆ", "मूंगफली"],
        "onion": ["onion", "ಈರುಳ್ಳಿ", "प्याज"],
        "potato": ["potato", "ಆಲೂಗಡ್ಡೆ", "आलू"],
    }
    for crop_id, words in aliases.items():
        if any(w in text_lower for w in words):
            return crop_id
    return None


class RaithannaEngine:
    """Central conversational orchestrator for Raithanna."""

    def __init__(self) -> None:
        self.name_kn = "ರೈತಣ್ಣ"
        self.name_en = "Raithanna"

    def respond(
        self,
        message: str,
        district: Optional[str] = "Davanagere",
        season: Optional[str] = "Kharif",
        lang_override: Optional[str] = None,
        context: Optional[str] = None,
        last_image_analysis: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        clean_text = (message or "").strip()
        detected_lang = lang_override or detect_language(clean_text)
        lang_mode = "kn" if detected_lang in ("kn", "kanglish") else ("hi" if detected_lang == "hi" else "en")
        is_kn = lang_mode == "kn"
        is_hi = lang_mode == "hi"
        norm_text = " ".join(clean_text.lower().split())
        dist = district or "Davanagere"
        seas = season or "Kharif"

        # ── 0. Explicit Follow-up referencing a previously uploaded saved image ──
        if last_image_analysis and any(
            w in norm_text
            for w in [
                "earlier image", "previous photo", "last image", "that plant", "that leaf",
                "that soil", "this plant", "this disease", "pesticide for it", "spray for it",
                "what should i spray", "treatment", "remedy", "dose", "fertilizer for this",
                "ಹಿಂದಿನ ಫೋಟೋ", "ಇದಕ್ಕೆ ಔಷಧ", "ಯಾವ ಔಷಧ", "ಪರಿಹಾರ", "ಗೊಬ್ಬರ", "उपचार", "दवा",
            ]
        ):
            return self._handle_followup_on_saved_image(last_image_analysis, norm_text, dist, lang_mode)

        # ── 1. Government Schemes ─────────────────────────────────────────────
        if any(
            w in norm_text
            for w in [
                "scheme", "yojana", "subsidy", "pm kisan", "pm-kisan", "raitha siri",
                "krishi bhagya", "fasal bima", "insurance", "ganga kalyana", "kcc",
                "ಸಬ್ಸಿಡಿ", "ಯೋಜನೆ", "ಕಿಸಾನ್", "ಭಾಗ್ಯ", "ವಿಮೆ", "ಸಹಾಯಧನ", "योजना", "सब्सिडी", "बीमा",
            ]
        ):
            return self._handle_schemes(lang_mode)

        # ── 2. APMC Mandi Rates ───────────────────────────────────────────────
        if any(
            w in norm_text
            for w in [
                "mandi", "price", "rate", "apmc", "market", "dar",
                "ಮಾರುಕಟ್ಟೆ", "ದರ", "ರೇಟ್", "ಎಪಿಎಂಸಿ", "ಕ್ವಿಂಟಾಲ್", "मंडी", "भाव", "रेट",
            ]
        ):
            return self._handle_mandi(dist, lang_mode)

        # ── 3. Weather Intelligence (Live ML Forecast Service) ────────────────
        if any(
            w in norm_text
            for w in [
                "weather", "rain", "forecast", "climate", "monsoon", "temperature",
                "male", "havamana", "ಮಳೆ", "ಹವಾಮಾನ", "ಮುನ್ಸೂಚನೆ", "ಉಷ್ಣಾಂಶ", "मौसम", "बारिश",
            ]
        ):
            return self._handle_weather_live(dist, seas, lang_mode)

        # ── 4. Pesticide / Disease / Pest Treatment (Verified CIBRC Engine) ───
        if any(
            w in norm_text
            for w in [
                "disease", "pest", "worm", "insect", "blight", "blast", "rust", "curl",
                "armyworm", "bollworm", "borer", "whitefly", "pesticide", "fungicide",
                "insecticide", "spray", "remedy", "cure", "treatment", "medicine", "spots",
                "ರೋಗ", "ಹುಳು", "ಕೀಟ", "ಅಂಗಮಾರಿ", "ಬೆಂಕಿ ರೋಗ", "ಔಷಧ", "ಪರಿಹಾರ", "ಸಿಂಪಡಿಸು",
                "रोग", "कीट", "दवा", "छिड़काव",
            ]
        ):
            return self._handle_disease_or_pesticide(norm_text, lang_mode)

        # ── 5. Soil Classification / Soil Health Guidance ─────────────────────
        has_soil_word = any(w in norm_text for w in ["soil", "mannu", "mitti", "ಮಣ್ಣು", "ಮಣ್ಣಿನ", "मिट्टी", "मृदा"])
        is_soil_asking = any(
            w in norm_text
            for w in [
                "type", "which", "what", "report", "test", "health", "ph", "red",
                "black", "sandy", "clay", "loam", "laterite", "alluvial",
                "ಯಾವ", "ಪ್ರಕಾರ", "ಪರೀಕ್ಷೆ", "ವರದಿ", "ಕೆಂಪು", "ಕಪ್ಪು", "जांच", "काली", "लाल",
            ]
        )
        if has_soil_word and (is_soil_asking or len(norm_text.split()) <= 4):
            return self._handle_soil_query(dist, norm_text, lang_mode)

        # ── 6. Fertilizer & Nutrient Deficiency Engine ────────────────────────
        if any(
            w in norm_text
            for w in [
                "fertilizer", "urea", "dap", "potash", "ssp", "mop", "npk", "zinc",
                "iron", "boron", "deficiency", "manure", "jeevamrutha", "compost",
                "gobara", "ಗೊಬ್ಬರ", "ಯೂರಿಯಾ", "ಪೋಷಕಾಂಶ", "ಜೀವಾಮೃತ", "ಡಿಎಪಿ", "ಸತು",
                "उर्वरक", "खाद", "यूरिया", "डीएपी",
            ]
        ):
            return self._handle_fertilizer_live(norm_text, dist, lang_mode)

        # ── 7. Crop Recommendation & Profitability (Live Crop Service) ────────
        if any(
            w in norm_text
            for w in [
                "recommend", "which crop", "best crop", "profit", "grow", "sow",
                "ಯಾವ ಬೆಳೆ", "ಉತ್ತಮ ಬೆಳೆ", "ಬೆಳೆ ಶಿಫಾರಸು", "ಲಾಭ", "कौन सी फसल", "मुनाफा",
            ]
        ):
            return self._handle_crop_advice_live(dist, seas, lang_mode)

        # ── 8. Greetings ──────────────────────────────────────────────────────
        pure_greetings = {
            "hi", "hello", "hey", "namaskara", "namaste", "raithanna",
            "ಹಲೋ", "ನಮಸ್ಕಾರ", "ನಮಸ್ತೆ", "ರೈತಣ್ಣ", "नमस्कार", "नमस्ते",
        }
        tokens = norm_text.split()
        if len(tokens) <= 3 and any(tok in pure_greetings for tok in tokens):
            return self._handle_greeting(dist, lang_mode)

        # ── 9. Agricultural Knowledge RAG Search (ICAR / UAS Grounded) ────────
        rag_res = self._handle_rag_query(clean_text, dist, lang_mode)
        if rag_res is not None:
            return rag_res

        # ── 10. Optional Gemini Fallback (only if user explicitly sets key) ──
        try:
            from plugin.raithanna_bot.gemini_service import chat_with_gemini, is_gemini_available
            if is_gemini_available():
                gem_res = chat_with_gemini(
                    message=clean_text, district=dist, season=seas, lang=lang_mode
                )
                if gem_res.get("status") == "success":
                    return {
                        "intent": "gemini_chat",
                        "reply": gem_res["reply"],
                        "chips": gem_res.get("chips", []),
                        "sources": ["Gemini Agricultural Reasoning Assistant"],
                    }
        except Exception as exc:
            logger.warning("Gemini fallback skipped: %s", exc)

        # ── 11. Honest Uncertainty + Guided Menu ──────────────────────────────
        return self._handle_default(clean_text, dist, lang_mode)

    # ── Specialized Handlers ──────────────────────────────────────────────────

    def _handle_followup_on_saved_image(
        self, saved: Dict[str, Any], norm_text: str, district: str, lang_mode: str
    ) -> Dict[str, Any]:
        from backend.app.services.fertilizer_engine import compute_fertilizer_recommendation
        from backend.app.services.pesticide_engine import validate_and_recommend_pesticide

        crop = saved.get("predicted_crop") or "tomato"
        cond = saved.get("predicted_condition") or saved.get("predicted_pest") or ""
        req_id = saved.get("image_request_id", "")

        if any(w in norm_text for w in ["fertilizer", "npk", "urea", "gobara", "ಗೊಬ್ಬರ", "खाद"]):
            fplan = compute_fertilizer_recommendation(crop=crop, district=district)
            reply = (
                f"[Saved Photo Follow-up | ID: {req_id[:8]}]\n"
                f"Crop identified in previous photo: {crop.title()}\n"
                f"• Nutrient Plan ({fplan['unit']}): N={fplan['adjusted_nutrients']['N']['value']}, "
                f"P2O5={fplan['adjusted_nutrients']['P2O5']['value']}, K2O={fplan['adjusted_nutrients']['K2O']['value']}\n"
                f"• Split Schedule: {fplan['split_schedule']}\n"
                f"• Micronutrients: {fplan['micronutrients']}\n"
                f"Source: {fplan['source_reference']}"
            )
            return {
                "intent": "saved_image_fertilizer_followup",
                "reply": reply,
                "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)"],
                "sources": [fplan["source_reference"]],
            }

        if cond:
            pest_rec = validate_and_recommend_pesticide(crop=crop, target_condition=cond, lang=lang_mode)
            chems = pest_rec.get("verified_chemicals", [])
            chem_line = (
                f"{chems[0]['active_ingredient']} @ {chems[0]['dose']} (PHI: {chems[0]['phi_days']} days)"
                if chems
                else pest_rec["safety_notice"]
            )
            reply = (
                f"[Saved Photo Follow-up | ID: {req_id[:8]}]\n"
                f"• Previous Visual Diagnosis: {crop.title()} — {cond}\n"
                f"• IPM Priority (Cultural/Botanical): {pest_rec['ipm_priority'].get('botanical') or pest_rec['ipm_priority'].get('cultural')}\n"
                f"• Verified CIBRC Option: {chem_line}\n"
                f"• Safety Notice: {pest_rec['safety_notice']}"
            )
            return {
                "intent": "saved_image_treatment_followup",
                "reply": reply,
                "chips": ["ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಇಂದಿನ ಹವಾಮಾನ"],
                "sources": [chems[0]["source_reference"]] if chems else ["ICAR / CIBRC IPM Stewardship"],
            }

        return self._handle_crop_advice_live(district, "Kharif", lang_mode)

    def _handle_weather_live(self, district: str, season: str, lang_mode: str) -> Dict[str, Any]:
        try:
            from app.model_loader import get_registry
            from app.services.weather_service import get_weather_forecast

            reg = get_registry()
            fc = get_weather_forecast(reg.weather_bundle, reg.weather_hist, district=district, days=7)
            s = fc.summary
            d0 = fc.days[0] if fc.days else None
            avg_rain_prob = s.get("avg_rain_probability_pct", 0.0)
            tot_rain = s.get("total_expected_rain_mm", 0.0)
            max_t = s.get("avg_temp_max_c", 30.0)
            min_t = d0.temp_min_c if (d0 and d0.temp_min_c is not None) else 20.0
            hum = d0.humidity_pct if (d0 and d0.humidity_pct is not None) else 65.0
            adv = s.get("irrigation_advisory", "")

            if lang_mode == "kn":
                reply = (
                    f"🌦️ **{fc.district} ಜಿಲ್ಲೆಯ 7-ದಿನಗಳ ಕೃಷಿ ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ (ML Forecast):**\n\n"
                    f"• **ಸರಾಸರಿ ಗರಿಷ್ಠ / ಕನಿಷ್ಠ ಉಷ್ಣಾಂಶ:** {max_t}°C / {min_t}°C\n"
                    f"• **ಸಾಪೇಕ್ಷ ಆರ್ದ್ರತೆ (Humidity):** {hum}%\n"
                    f"• **ಮಳೆಯ ಸಂಭವನೀಯತೆ:** {avg_rain_prob}% (7 ದಿನಗಳ ಒಟ್ಟು ನಿರೀಕ್ಷಿತ ಮಳೆ: {tot_rain} mm)\n\n"
                    f"⚠️ **ಕ್ಷೇತ್ರ ಸಲಹೆ:** {adv}\n"
                    f"ಮೂಲ: AgroTech Karnataka District Weather XGBoost + Climatology Model ({fc.forecast_from})"
                )
            elif lang_mode == "hi":
                reply = (
                    f"🌦️ **{fc.district} जिले का 7-दिवसीय कृषि मौसम पूर्वानुमान:**\n\n"
                    f"• **तापमान:** {min_t}°C – {max_t}°C | **नमी:** {hum}%\n"
                    f"• **बारिश की संभावना:** {avg_rain_prob}% (अनुमानित कुल वर्षा: {tot_rain} mm)\n\n"
                    f"⚠️ **कृषि सलाह:** {adv}"
                )
            else:
                reply = (
                    f"🌦️ **7-Day Agro-Weather Forecast for {fc.district} District (Live Model):**\n\n"
                    f"• **Temperature Range:** {min_t}°C to {max_t}°C | **Humidity:** {hum}%\n"
                    f"• **Rain Probability:** {avg_rain_prob}% (7-day expected rainfall: {tot_rain} mm)\n\n"
                    f"⚠️ **Field Advisory:** {adv}\n"
                    f"Source: Karnataka District Weather XGBoost Model (From {fc.forecast_from})"
                )
            return {
                "intent": "weather_advisory",
                "reply": reply,
                "chips": ["ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)", "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು"],
                "sources": ["AgroTech Karnataka Weather XGBoost Model & Historical Climatology"],
            }
        except Exception as exc:
            logger.warning("Live weather lookup failed (%s), returning transparent fallback", exc)
            return {
                "intent": "weather_advisory",
                "reply": (
                    f"Weather data for '{district}' is currently unavailable from the district model ({exc}). "
                    "Please verify your Karnataka district name or consult IMD Meghdoot advisory."
                ),
                "chips": ["ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು"],
                "sources": ["IMD Agromet Advisory"],
            }

    def _handle_crop_advice_live(self, district: str, season: str, lang_mode: str) -> Dict[str, Any]:
        try:
            from app.model_loader import get_registry
            from app.services.crop_service import recommend_crops
            from app.services.location_service import find_location, resolve_soil, resolve_weather

            reg = get_registry()
            loc = find_location(reg.taluk_soil, None, district)
            soil_vals, _ = resolve_soil(loc, None, None, None, None)
            wx_vals, _ = resolve_weather(loc, season, reg.weather_hist, None, None, None)
            recs = recommend_crops(
                model=reg.crop_model,
                encoder=reg.crop_encoder,
                features=reg.crop_features,
                crop_ranges=reg.crop_ranges,
                soil=soil_vals,
                weather=wx_vals,
                crop_master=reg.crop_master,
                yield_feats=reg.yield_feats,
                yield_model=reg.yield_model,
                yield_features=reg.yield_features,
                district=str(loc["district"]),
                season=season,
                top_n=3,
                soil_type=str(loc["dominant_soil"]),
            )
            lines = []
            if lang_mode == "kn":
                lines.append(f"🌾 **{loc['district']} ಜಿಲ್ಲೆಗೆ ({loc['dominant_soil']} ಮಣ್ಣು, {season} ಹಂಗಾಮು) ML ಬೆಳೆ ಶಿಫಾರಸುಗಳು:**\n")
                for i, c in enumerate(recs, 1):
                    lines.append(f"{i}. **{c.crop.upper()}** (ಅನುಕೂಲತೆ: {c.suitability_score}%) — ಲಾಭ: {c.profit_estimate or 'N/A'}")
                    lines.append(f"   • ಕಾರಣ: {c.soil_suitability or c.market_demand or 'Optimal soil/climate match'}")
            else:
                lines.append(f"🌾 **Top ML Crop Recommendations for {loc['district']} ({loc['dominant_soil']} soil, {season}):**\n")
                for i, c in enumerate(recs, 1):
                    lines.append(f"{i}. **{c.crop.upper()}** (Suitability: {c.suitability_score}%) — Profit: {c.profit_estimate or 'N/A'}")
                    lines.append(f"   • Why: {c.soil_suitability or c.market_demand or 'Optimal soil/climate match'}")
            lines.append("\nSource: AgroTech Random Forest Crop Classifier + XGBoost Yield & UAS Karnataka MCDA")
            return {
                "intent": "crop_advice",
                "reply": "\n".join(lines),
                "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)", "ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ"],
                "sources": ["AgroTech Crop Recommendation ML Pipeline & UAS Karnataka"],
            }
        except Exception as exc:
            logger.warning("Live crop advice failed (%s)", exc)
            return self._handle_rag_query(f"{district} {season} crop recommendation", district, lang_mode) or self._handle_default("", district, lang_mode)

    def _handle_schemes(self, lang_mode: str) -> Dict[str, Any]:
        if lang_mode == "kn":
            lines = ["🏛️ **ಕರ್ನಾಟಕ ರೈತರಿಗೆ ಪ್ರಮುಖ ಸರ್ಕಾರಿ ಸಬ್ಸಿಡಿ ಮತ್ತು ಯೋಜನೆಗಳು:**\n"]
            for s in SCHEMES_DATA[:5]:
                lines.append(f"📌 **{s['name_kn']}**\n• ವಿವರ: {s['benefits_kn']}\n• ಪೋರ್ಟಲ್: `{s['portal']}`\n")
            lines.append("💡 **ಸಲಹೆ:** FRUITS ID ನೋಂದಣಿ (fruits.karnataka.gov.in) ಪೂರ್ಣಗೊಳಿಸಿ.")
        elif lang_mode == "hi":
            lines = ["🏛️ **कर्नाटक व केंद्र सरकार की प्रमुख किसान योजनाएं:**\n"]
            for s in SCHEMES_DATA[:5]:
                lines.append(f"📌 **{s['name_en']}**\n• लाभ: {s['benefits_en']}\n• पोर्टल: `{s['portal']}`\n")
        else:
            lines = ["🏛️ **Key Karnataka & Central Government Farmer Schemes:**\n"]
            for s in SCHEMES_DATA[:5]:
                lines.append(f"📌 **{s['name_en']}**\n• Benefits: {s['benefits_en']}\n• Portal: `{s['portal']}`\n")
        return {
            "intent": "govt_schemes",
            "reply": "\n".join(lines),
            "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)"],
            "sources": ["Karnataka Raitamitra Portal (raitamitra.karnataka.gov.in)", "PM-KISAN & Samrakshane"],
        }

    def _handle_mandi(self, district: str, lang_mode: str) -> Dict[str, Any]:
        matched_dist = next(
            (k for k in MANDI_RATES_DATA if district.lower() in k.lower() or k.lower() in district.lower()),
            "Davanagere",
        )
        items = MANDI_RATES_DATA[matched_dist]
        if lang_mode == "kn":
            lines = [f"💰 **{matched_dist} ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ದರ (Reference Quintal Rate):**\n"]
            for it in items:
                lines.append(f"• **{it['crop']}** ({it['variety']}): ₹{it['modal']} (₹{it['min']}–₹{it['max']})")
            lines.append("\n📈 ದೈನಂದಿನ ಲೈವ್ ದರಗಳಿಗೆ `agmarknet.gov.in` / e-NAM ಪರಿಶೀಲಿಸಿ.")
        else:
            lines = [f"💰 **APMC Mandi Reference Rates for {matched_dist} (₹ / Quintal):**\n"]
            for it in items:
                lines.append(f"• **{it['crop']}** ({it['variety']}): Modal ₹{it['modal']} (Min: ₹{it['min']} – Max: ₹{it['max']})")
            lines.append("\n📈 Check `agmarknet.gov.in` for today's live e-NAM auction updates.")
        return {
            "intent": "mandi_rates",
            "reply": "\n".join(lines),
            "chips": ["ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು", "ಇಂದಿನ ಹವಾಮಾನ", "ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ"],
            "sources": ["Agmarknet / Karnataka APMC Reference Rates"],
        }

    def _handle_disease_or_pesticide(self, query: str, lang_mode: str) -> Dict[str, Any]:
        from backend.app.services.pesticide_engine import validate_and_recommend_pesticide

        crop = _detect_crop_mention(query) or "tomato"
        cond = "tomato_early_blight"
        if any(w in query for w in ["armyworm", "ಸೈನಿಕ", "fall"]):
            crop, cond = "maize", "maize_fall_armyworm"
        elif any(w in query for w in ["blast", "ಬೆಂಕಿ", "ಕತ್ತರಿ"]):
            crop, cond = ("ragi" if "ragi" in query else "rice"), ("ragi_blast" if "ragi" in query else "rice_blast")
        elif any(w in query for w in ["brown spot", "ಕಂದು ಚುಕ್ಕೆ"]):
            crop, cond = "rice", "rice_brown_spot"
        elif any(w in query for w in ["tungro", "ಟಂಗ್ರೋ"]):
            crop, cond = "rice", "rice_tungro"
        elif any(w in query for w in ["bacterial", "ಬ್ಯಾಕ್ಟೀರಿಯಾ"]):
            if crop == "rice":
                cond = "rice_bacterial_blight"
            elif crop == "cotton":
                cond = "cotton_bacterial_blight"
            elif crop == "chilli":
                cond = "chilli_bacterial_spot"
            else:
                cond = "tomato_bacterial_spot"
        elif any(w in query for w in ["anthracnose", "ಕೊಳೆ"]):
            crop, cond = "chilli", "chilli_anthracnose"
        elif any(w in query for w in ["bollworm", "ಗುಲಾಬಿ"]):
            crop, cond = "cotton", "pink_bollworm"
        elif any(w in query for w in ["yvmv", "yellow vein", "ಹಳದಿ ನರ"]) or (crop == "okra" and "yellow" in query):
            crop, cond = "okra", "okra_yellow_vein_mosaic"
        elif any(w in query for w in ["curl", "ಮುರುಟು", "ಮುದುಡು"]):
            cond = f"{crop}_leaf_curl" if crop in ("tomato", "chilli") else "tomato_leaf_curl"
        elif any(w in query for w in ["late blight", "ಲೇಟ್ ಬ್ಲೈಟ್"]):
            cond = "tomato_late_blight"
        elif any(w in query for w in ["koleroga", "ಕೊಳೆರೋಗ"]):
            crop, cond = "arecanut", "arecanut_koleroga"
        elif any(w in query for w in ["rust", "ತುಕ್ಕು"]):
            cond = "wheat_leaf_rust" if crop == "wheat" else "maize_common_rust"
        elif any(w in query for w in ["whitefly", "ಬಿಳಿ ನೊಣ", "aphid", "thrips"]):
            cond = "whitefly"

        diag = DISEASE_REMEDIES.get(cond, DISEASE_REMEDIES["tomato_early_blight"])
        cibrc = validate_and_recommend_pesticide(crop=crop, target_condition=cond, lang=lang_mode)
        chems = cibrc.get("verified_chemicals", [])

        if chems:
            c0 = chems[0]
            chem_str = f"{c0['active_ingredient']} @ {c0['dose']} ({c0['water_volume']}) | PHI: {c0['phi_days']} days"
            src = c0["source_reference"]
        else:
            chem_str = cibrc["safety_notice"]
            src = "CIBRC Safety & KVK Consultation Policy"

        if lang_mode == "kn":
            reply = (
                f"🔬 **ರೋಗ / ಕೀಟ ಹಾಗೂ ಪ್ರಮಾಣೀಕೃತ ನಿರ್ವಹಣೆ:** {diag['name_kn']}\n\n"
                f"• **ಲಕ್ಷಣಗಳು:** {diag['symptoms_kn']}\n"
                f"• **ಸಾವಯವ & IPM (ಮೊದಲ ಆದ್ಯತೆ):** {diag['remedy_organic_kn']}\n"
                f"• **CIBRC ಪ್ರಮಾಣೀಕೃತ ರಾಸಾಯನಿಕ:** {chem_str}\n"
                f"• **ಸುರಕ್ಷತೆ:** {cibrc['safety_notice']}\n"
                f"• **ಮೂಲ:** {src}"
            )
        else:
            reply = (
                f"🔬 **Verified Disease/Pest Guidance ({crop.title()}):** {diag['name_en']}\n\n"
                f"• **Observed Symptoms:** {diag['symptoms_en']}\n"
                f"• **IPM & Organic Priority:** {diag['remedy_organic_en']}\n"
                f"• **CIBRC Verified Option:** {chem_str}\n"
                f"• **Safety & PPE:** {cibrc['safety_notice']}\n"
                f"• **Source:** {src}"
            )
        return {
            "intent": "crop_disease",
            "reply": reply,
            "chips": ["ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಇಂದಿನ ಹವಾಮಾನ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)"],
            "sources": [src],
        }

    def _handle_soil_query(self, district: str, query: str, lang_mode: str) -> Dict[str, Any]:
        if any(w in query for w in ["red", "kempu", "ಕೆಂಪು", "लाल"]):
            reply_en = (
                "🔴 **Red Soil / Red Laterite Soil Profile:**\n"
                "• **Characteristics:** Iron-oxide rich, well-drained sandy loam to clay loam, slightly acidic (typical pH 5.5-6.8), low P fixation.\n"
                "• **Note on Lab Values:** Exact soil pH, NPK, EC, and Organic Carbon require a Soil Health Card laboratory test.\n"
                "• **Suitable Karnataka Crops:** Ragi, Groundnut, Tomato, Chilli, Maize, Mango.\n"
                "• **Management:** Apply 2 tonnes FYM/acre; prefer SSP over DAP in acidic red soils; apply lime only after pH confirmation."
            )
            reply_kn = (
                "🔴 **ಕೆಂಪು ಮಣ್ಣು (Red Laterite / Sandy Loam Soil):**\n"
                "• **ಗುಣಲಕ್ಷಣಗಳು:** ಕಬ್ಬಿಣಾಂಶ ಸಮೃದ್ಧ, ಸರಾಗ ನೀರು ಬಸಿಯುವ ಹಗುರ ವಿನ್ಯಾಸ.\n"
                "• **ಪ್ರಮುಖ ಸೂಚನೆ:** ನಿಖರವಾದ pH, ಸಾರಜನಕ (N), ರಂಜಕ (P), ಪೊಟ್ಯಾಷ್ (K) ಮೌಲ್ಯಗಳಿಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಪ್ರಯೋಗಾಲಯದ ವರದಿ ಕಡ್ಡಾಯ.\n"
                "• **ಸೂಕ್ತ ಬೆಳೆಗಳು:** ರಾಗಿ, ಶೇಂಗಾ, ಟೊಮೆಟೊ, ಮೆಣಸಿನಕಾಯಿ, ಮಾವು."
            )
            return {
                "intent": "soil_info",
                "reply": reply_kn if lang_mode == "kn" else reply_en,
                "chips": ["ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು"],
                "sources": ["ISRIC SoilGrids & ICAR Soil Health Card Guidelines"],
            }

        if any(w in query for w in ["black", "kappu", "ಕಪ್ಪು", "काली"]):
            reply_en = (
                "🖤 **Black Cotton Soil (Vertisol / Regur):**\n"
                "• **Characteristics:** High swelling-shrinking clay content, deep moisture retention, cracks when dry.\n"
                "• **Suitable Crops:** Cotton, Maize, Chickpea, Pigeonpea (Tur), Sorghum, Sunflower.\n"
                "• **Management:** Ensure drainage trenches to avoid waterlogging; incorporate 2 tonnes FYM/acre + Zinc/Iron if calcareous."
            )
            reply_kn = (
                "🖤 **ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು (Black Cotton / Vertisol):**\n"
                "• **ಗುಣಲಕ್ಷಣಗಳು:** ಹೆಚ್ಚಿನ ಜೇಡಿ ಅಂಶ ಮತ್ತು ತೇವಾಂಶ ಹಿಡಿದಿಡುವ ಸಾಮರ್ಥ್ಯ, ಒಣಗಿದಾಗ ಬಿರುಕುಗಳು.\n"
                "• **ಸೂಕ್ತ ಬೆಳೆಗಳು:** ಹತ್ತಿ, ಮೆಕ್ಕೆಜೋಳ, ಕಡಲೆ, ತೊಗರಿ, ಜೋಳ.\n"
                "• **ನಿರ್ವಹಣೆ:** ಬಸಿಗಾಲುವೆ ಮಾಡಿ ನೀರು ನಿಲ್ಲದಂತೆ ತಡೆಯಿರಿ, ಎಕರೆಗೆ 2 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಬಳಸಿ."
            )
            return {
                "intent": "soil_info",
                "reply": reply_kn if lang_mode == "kn" else reply_en,
                "chips": ["ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು"],
                "sources": ["ICAR NBSS&LUP Karnataka Soil Atlas"],
            }

        reply = (
            f"🌍 **{district} ಜಿಲ್ಲೆಯ ಮಣ್ಣಿನ ಮಾಹಿತಿ:**\n"
            f"ನಿಮ್ಮ ಹೊಲದ ಮಣ್ಣಿನ ಫೋಟೋ (📷) ಅಥವಾ ಮಣ್ಣು ಪರೀಕ್ಷೆ ವರದಿ PDF/ಅಂಕಿಅಂಶಗಳನ್ನು (🧪) ಅಪ್ಲೋಡ್ ಮಾಡಿ. "
            f"ಗಮನಿಸಿ: ಕೇವಲ ಫೋಟೋದಿಂದ ಮಣ್ಣಿನ ಪ್ರಕಾರ/ವಿನ್ಯಾಸ ಮಾತ್ರ ಗುರುತಿಸಬಹುದು; ನಿಖರ pH ಮತ್ತು NPK ತಿಳಿಯಲು ಮಣ್ಣು ಪರೀಕ್ಷೆ ವರದಿ ಅಗತ್ಯ."
            if lang_mode == "kn"
            else f"🌍 **Soil Intelligence ({district}):**\nUpload a soil photo (📷) for texture/soil-type classification OR upload your Soil Health Card PDF / enter lab values (🧪) for exact NPK fertilizer recommendations. Note: Photos alone cannot measure exact pH or NPK."
        )
        return {
            "intent": "soil_info",
            "reply": reply,
            "chips": ["ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು"],
            "sources": ["Karnataka Soil Health Card Portal (soilhealth.dac.gov.in)"],
        }

    def _handle_fertilizer_live(self, query: str, district: str, lang_mode: str) -> Dict[str, Any]:
        from backend.app.services.fertilizer_engine import (
            NUTRIENT_DEFICIENCY_GUIDE,
            compute_fertilizer_recommendation,
        )

        # Check specific nutrient deficiency queries first
        for nut_key, guide in NUTRIENT_DEFICIENCY_GUIDE.items():
            if nut_key in query or (nut_key == "nitrogen" and "urea" in query) or (nut_key == "zinc" and "ಸತು" in query):
                if lang_mode == "kn":
                    reply = (
                        f"🧪 **{guide['name_kn']}:**\n"
                        f"• **ಲಕ್ಷಣಗಳು:** {guide['symptoms_kn']}\n"
                        f"• **ರಾಸಾಯನಿಕ ಗೊಬ್ಬರ:** {guide['fertilizer_source']}\n"
                        f"• **ಸಿಂಪಡಣೆ / ವಿಧಾನ:** {guide['correction_foliar']}\n"
                        f"• **ಸಾವಯವ ಪರ್ಯಾಯ:** {guide['organic_source']}\n"
                        f"ಮೂಲ: {guide['source_reference']}"
                    )
                else:
                    reply = (
                        f"🧪 **{guide['name_en']}:**\n"
                        f"• **Deficiency Symptoms:** {guide['symptoms_en']}\n"
                        f"• **Fertilizer Source:** {guide['fertilizer_source']}\n"
                        f"• **Application:** {guide['correction_foliar']}\n"
                        f"• **Organic Support:** {guide['organic_source']}\n"
                        f"Source: {guide['source_reference']}"
                    )
                return {
                    "intent": "fertilizer_guide",
                    "reply": reply,
                    "chips": ["ಮಣ್ಣು ವಿಶ್ಲೇಷಣೆ", "ಉತ್ತಮ ಬೆಳೆ ಶಿಫಾರಸು"],
                    "sources": [guide["source_reference"]],
                }

        crop = _detect_crop_mention(query) or "maize"
        irr = "rainfed" if "rainfed" in query or "ಮಳೆಯಾಶ್ರಿತ" in query else "irrigated"
        fplan = compute_fertilizer_recommendation(crop=crop, irrigation=irr, district=district)
        if lang_mode == "kn":
            reply = (
                f"🧪 **{crop.title()} ಬೆಳೆಗೆ ವೈಜ್ಞಾನಿಕ ಗೊಬ್ಬರ ಪ್ರಮಾಣ ({irr}, {fplan['unit']}):**\n"
                f"• **ಶಿಫಾರಸು ಪೋಷಕಾಂಶಗಳು:** N={fplan['adjusted_nutrients']['N']['value']}, "
                f"P2O5={fplan['adjusted_nutrients']['P2O5']['value']}, K2O={fplan['adjusted_nutrients']['K2O']['value']}\n"
                f"• **ಗೊಬ್ಬರದ ಪ್ರಮಾಣ:** ಯೂರಿಯಾ {fplan['commercial_fertilizer_equivalent']['Urea_46N']} | "
                f"SSP {fplan['commercial_fertilizer_equivalent']['SSP_16P2O5']} | MOP {fplan['commercial_fertilizer_equivalent']['MOP_60K2O']}\n"
                f"• **ಹಂತ ಹಂತದ ವೇಳಾಪಟ್ಟಿ:** {fplan['split_schedule']}\n"
                f"• **ಲಘು ಪೋಷಕಾಂಶಗಳು:** {fplan['micronutrients']}\n"
                f"💡 ನಿಖರ ಲೆಕ್ಕಾಚಾರಕ್ಕಾಗಿ ನಿಮ್ಮ Soil Health Card (🧪) ಮೌಲ್ಯಗಳನ್ನು ನಮೂದಿಸಿ."
            )
        else:
            reply = (
                f"🧪 **Verified Fertilizer Schedule for {crop.title()} ({irr}, {fplan['unit']}):**\n"
                f"• **Recommended NPK:** N={fplan['adjusted_nutrients']['N']['value']}, "
                f"P2O5={fplan['adjusted_nutrients']['P2O5']['value']}, K2O={fplan['adjusted_nutrients']['K2O']['value']}\n"
                f"• **Product Equivalent:** Urea {fplan['commercial_fertilizer_equivalent']['Urea_46N']} | "
                f"SSP {fplan['commercial_fertilizer_equivalent']['SSP_16P2O5']} | MOP {fplan['commercial_fertilizer_equivalent']['MOP_60K2O']}\n"
                f"• **Split Timing:** {fplan['split_schedule']}\n"
                f"• **Micronutrients:** {fplan['micronutrients']}\n"
                f"Source: {fplan['source_reference']}"
            )
        return {
            "intent": "fertilizer_guide",
            "reply": reply,
            "chips": ["ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ", "ಇಂದಿನ ಹವಾಮಾನ"],
            "sources": [fplan["source_reference"]],
        }

    def _handle_rag_query(self, query: str, district: str, lang_mode: str) -> Optional[Dict[str, Any]]:
        from backend.app.services.rag_engine import rag_engine

        hits = rag_engine.search(query, top_k=2, min_score=0.04)
        if not hits:
            return None

        top = hits[0]
        if lang_mode == "kn":
            reply = (
                f"📚 **{top['title']}**\n\n"
                f"{top['content_kn']}\n\n"
                f"📖 **ಉಲ್ಲೇಖ / ಮೂಲ:** {top['source']} ({top['reference_url']})"
            )
        else:
            reply = (
                f"📚 **{top['title']}**\n\n"
                f"{top['content_en']}\n\n"
                f"📖 **Verified Source:** {top['source']} ({top['reference_url']})"
            )
        return {
            "intent": "rag_knowledge",
            "reply": reply,
            "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಗೊಬ್ಬರ ಮತ್ತು ಪೋಷಕಾಂಶ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)"],
            "sources": [f"{h['source']} — {h['title']}" for h in hits],
        }

    def _handle_greeting(self, district: str, lang_mode: str) -> Dict[str, Any]:
        if lang_mode == "kn":
            reply = (
                f"ನಮಸ್ಕಾರ ರೈತ ಬಂಧುವೇ! 🙏 ನಾನು ನಿಮ್ಮ ರೈತಣ್ಣ.\n"
                f"{district} ಜಿಲ್ಲೆಯ ಬೆಳೆ, ರೋಗ ಪತ್ತೆ (📷), ಮಣ್ಣು ಪರೀಕ್ಷೆ (🧪), ಹವಾಮಾನ, "
                f"ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು ಅಥವಾ ಎಪಿಎಂಸಿ ದರಗಳ ಬಗ್ಗೆ ಕೇಳಿ!"
            )
        elif lang_mode == "hi":
            reply = f"नमस्कार किसान भाई! 🙏 मैं रायतण्णा हूँ। {district} जिले की खेती, फसल रोग, मिट्टी जांच या मौसम के बारे में पूछें।"
        else:
            reply = (
                f"Namaskara Farmer Friend! 🙏 I am Raithanna.\n"
                f"How can I help your farming in {district} today? Upload a plant, leaf, pest, or soil photo (📷), "
                f"enter a Soil Health Card (🧪), start Voice Call mode (📞), or ask any question!"
            )
        return {
            "intent": "greeting",
            "reply": reply,
            "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)", "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು"],
            "sources": [],
        }

    def _handle_default(self, message: str, district: str, lang_mode: str) -> Dict[str, Any]:
        if lang_mode == "kn":
            reply = (
                f"ನಿಮ್ಮ ಪ್ರಶ್ನೆ: *\"{message}\"*\n\n"
                f"ಈ ನಿರ್ದಿಷ್ಟ ವಿಷಯಕ್ಕೆ ನನ್ನ ಪ್ರಮಾಣೀಕೃತ ಕೃಷಿ ಜ್ಞಾನ ಕೋಶದಲ್ಲಿ ನೇರ ಉಲ್ಲೇಖ ಸಿಗಲಿಲ್ಲ (ತಪ್ಪು ಮಾಹಿತಿ ನೀಡುವುದಿಲ್ಲ).\n"
                f"• ನಾನು **ಸಸ್ಯ ಗುರುತಿಸುವಿಕೆ, ಬೆಳೆ ರೋಗ/ಕೀಟ ಪತ್ತೆ (📷), ಮಣ್ಣು ವರದಿ (🧪), {district} ಹವಾಮಾನ, ಗೊಬ್ಬರ, ಎಪಿಎಂಸಿ ದರ ಮತ್ತು ಸರ್ಕಾರಿ ಯೋಜನೆಗಳಲ್ಲಿ** ನಿಖರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.\n"
                f"• ಸಂಕೀರ್ಣ ಸ್ಥಳೀಯ ಸಮಸ್ಯೆಗಳಿಗೆ ನಿಮ್ಮ ಹತ್ತಿರದ **ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ (RSK) / KVK** ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."
            )
        else:
            reply = (
                f"Regarding your question: *\"{message}\"*\n\n"
                f"I could not find a verified ICAR/UAS reference directly matching that query in my offline agricultural knowledge base, and I will not guess unverified advice.\n"
                f"• You can upload a **plant/leaf/pest/soil photo (📷)**, upload a **Soil Health Card PDF (🧪)**, or ask about crops, fertilizers, weather in **{district}**, APMC prices, or government schemes.\n"
                f"• For specialized local agronomy issues, please consult your nearest **Krishi Vigyan Kendra (KVK)**."
            )
        return {
            "intent": "uncertain_general",
            "reply": reply,
            "chips": ["ಇಂದಿನ ಹವಾಮಾನ", "ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ", "ಮಾರುಕಟ್ಟೆ ದರ (APMC)", "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು"],
            "sources": [],
        }
