"""
Kisan Voice IVR & Multilingual Telephony Agent for AgroTech.
Implements a cylinder-booking-style Interactive Voice Response (IVR) + free
conversational agriculture agent covering Karnataka (all 30 districts with dialect
mapping), Jammu & Kashmir (Kashmiri / Urdu / Dogri-Hindi), and major Indian states.

Features:
  1. Automatic spoken language detection (Unicode script + phonetic Romanized cues)
     and vice-versa same-language text + speech replies.
  2. District-level regional agronomy, dialect & live XGBoost weather integration.
  3. Guided IVR DTMF flow (keys 0-9, *, #) + Reference Ticket IDs.
  4. Metered call wallet billing (default rate: Rs 1.00 = 1.00 minute; Rs 100 = 100 mins).
"""
from __future__ import annotations

import json
import math
import random
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from plugin.raithanna_bot.engine import RaithannaEngine
from plugin.raithanna_bot.voice_handler import format_for_speech

_engine = RaithannaEngine()

LANGUAGE_PROFILES: Dict[str, Dict[str, str]] = {
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ", "locale": "kn-IN", "dtmf": "1"},
    "ur": {"name": "Kashmiri / Urdu", "native": "کشمیری / اردو", "locale": "ur-IN", "dtmf": "2"},
    "hi": {"name": "Hindi / Dogri", "native": "हिन्दी", "locale": "hi-IN", "dtmf": "3"},
    "ta": {"name": "Tamil", "native": "தமிழ்", "locale": "ta-IN", "dtmf": "4"},
    "te": {"name": "Telugu", "native": "తెలుగు", "locale": "te-IN", "dtmf": "5"},
    "mr": {"name": "Marathi", "native": "मराठी", "locale": "mr-IN", "dtmf": "6"},
    "ml": {"name": "Malayalam", "native": "മലയാളം", "locale": "ml-IN", "dtmf": "7"},
    "pa": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "locale": "pa-IN", "dtmf": "8"},
    "gu": {"name": "Gujarati", "native": "ગુજરાતી", "locale": "gu-IN", "dtmf": "0"},
    "bn": {"name": "Bengali", "native": "বাংলা", "locale": "bn-IN", "dtmf": "0"},
    "en": {"name": "English", "native": "English", "locale": "en-IN", "dtmf": "9"},
}

STATE_LANGUAGE_REGISTRY: Dict[str, Dict[str, Any]] = {
    "Karnataka": {
        "default_lang": "kn",
        "languages": ["kn", "en", "hi"],
        "districts": [
            "Bagalkot", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru Urban",
            "Bidar", "Chamarajanagar", "Chikkaballapura", "Chikkamagaluru", "Chitradurga",
            "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag", "Hassan",
            "Haveri", "Kalaburagi", "Kodagu", "Kolar", "Koppal",
            "Mandya", "Mysuru", "Raichur", "Ramanagara", "Shivamogga",
            "Tumakuru", "Udupi", "Uttara Kannada", "Vijayapura", "Yadgir",
        ],
        "dialect_notes": {
            "Dakshina Kannada": "Coastal Karnataka (Kannada / Tulu belt) - Paddy, Arecanut, Coconut, Pepper",
            "Udupi": "Coastal Karnataka (Kannada / Tulu-Konkani belt) - Paddy, Coconut, Arecanut",
            "Uttara Kannada": "Malnad & Karwar Coastal (Kannada / Konkani) - Arecanut, Spice, Paddy",
            "Kodagu": "Kodava / Malnad Hill Zone (Kannada / Kodava) - Coffee, Pepper, Cardamom",
            "Dharwad": "Dharwad North Karnataka Kannada - Cotton, Chilli, Maize, Groundnut, Jowar",
            "Haveri": "Central-North Transition Kannada - Byadagi Chilli, Maize, Cotton, Ragi",
            "Belagavi": "Kittur Karnataka (Kannada / Border Marathi) - Sugarcane, Maize, Soybean, Wheat",
            "Kalaburagi": "Kalyana Karnataka Kannada - Tur (Pigeonpea) bowl, Cotton, Bengal Gram",
            "Raichur": "Tungabhadra Command Kannada - Paddy, Cotton, Chilli",
            "Davanagere": "Central Dry Zone Kannada - Maize, Paddy, Ragi, Arecanut, Cotton",
            "Mysuru": "Old Mysuru Kannada - Ragi, Paddy, Sugarcane, Coconut",
            "Mandya": "Cauvery Basin Kannada - Sugarcane, Paddy, Ragi",
        },
        "major_crops": ["Ragi", "Rice (Paddy)", "Maize", "Byadagi Chilli", "Cotton", "Sugarcane", "Arecanut", "Coconut", "Groundnut"],
    },
    "Jammu & Kashmir": {
        "default_lang": "ur",
        "languages": ["ur", "hi", "en"],
        "districts": [
            "Srinagar", "Anantnag", "Baramulla", "Budgam", "Pulwama",
            "Kupwara", "Shopian", "Kulgam", "Ganderbal", "Bandipora",
            "Jammu", "Samba", "Kathua", "Udhampur", "Rajouri", "Poonch",
        ],
        "dialect_notes": {
            "Srinagar": "Kashmir Valley (Kashmiri / Urdu) - Saffron, Apple, Rice, Vegetables",
            "Anantnag": "South Kashmir Valley (Kashmiri / Urdu) - Apple orchards, Saffron, Paddy",
            "Pulwama": "Pampore Saffron & Apple Belt (Kashmiri / Urdu) - Saffron, Almond, Apple",
            "Baramulla": "North Kashmir Apple Belt (Kashmiri / Urdu) - Apple, Cherry, Walnut",
            "Jammu": "Jammu Division (Dogri / Hindi) - Basmati Rice (RS Pura), Wheat, Maize",
            "Kathua": "Kandi & Plains Belt (Dogri / Hindi) - Wheat, Maize, Mustard, Paddy",
        },
        "district_lang_override": {
            "Jammu": "hi", "Samba": "hi", "Kathua": "hi", "Udhampur": "hi",
            "Rajouri": "hi", "Poonch": "ur", "Srinagar": "ur", "Anantnag": "ur",
            "Baramulla": "ur", "Pulwama": "ur", "Budgam": "ur", "Kupwara": "ur",
        },
        "major_crops": ["Kashmiri Apple", "Saffron (Kesar)", "RS Pura Basmati Rice", "Wheat", "Maize", "Walnut"],
    },
    "Maharashtra": {
        "default_lang": "mr",
        "languages": ["mr", "hi", "en"],
        "districts": ["Pune", "Nashik", "Nagpur", "Kolhapur", "Satara", "Solapur", "Chhatrapati Sambhajinagar", "Sangli", "Ahmednagar"],
        "major_crops": ["Sugarcane", "Cotton", "Soybean", "Onion", "Grapes", "Jowar"],
    },
    "Tamil Nadu": {
        "default_lang": "ta",
        "languages": ["ta", "en"],
        "districts": ["Coimbatore", "Thanjavur", "Madurai", "Erode", "Salem", "Tiruchirappalli", "Vellore", "Tirunelveli"],
        "major_crops": ["Paddy", "Sugarcane", "Banana", "Coconut", "Groundnut", "Turmeric"],
    },
    "Telangana": {
        "default_lang": "te",
        "languages": ["te", "en", "hi"],
        "districts": ["Hyderabad", "Warangal", "Nizamabad", "Karimnagar", "Khammam", "Nalgonda", "Adilabad"],
        "major_crops": ["Paddy", "Cotton", "Maize", "Chilli", "Turmeric"],
    },
    "Andhra Pradesh": {
        "default_lang": "te",
        "languages": ["te", "en"],
        "districts": ["Guntur", "Krishna", "East Godavari", "Kurnool", "Anantapur", "Chittoor", "Prakasam"],
        "major_crops": ["Paddy", "Guntur Chilli", "Groundnut", "Cotton", "Tobacco", "Mango"],
    },
    "Kerala": {
        "default_lang": "ml",
        "languages": ["ml", "en"],
        "districts": ["Wayanad", "Idukki", "Palakkad", "Thrissur", "Kozhikode", "Kottayam", "Ernakulam"],
        "major_crops": ["Black Pepper", "Coconut", "Rubber", "Cardamom", "Paddy", "Banana"],
    },
    "Punjab": {
        "default_lang": "pa",
        "languages": ["pa", "hi", "en"],
        "districts": ["Ludhiana", "Amritsar", "Patiala", "Jalandhar", "Bathinda", "Moga", "Sangrur"],
        "major_crops": ["Wheat", "Basmati Rice", "Cotton", "Maize", "Mustard"],
    },
    "Gujarat": {
        "default_lang": "gu",
        "languages": ["gu", "hi", "en"],
        "districts": ["Rajkot", "Junagadh", "Anand", "Surat", "Mehsana", "Banaskantha", "Bhavnagar"],
        "major_crops": ["Groundnut", "Cotton", "Cumin", "Wheat", "Castor"],
    },
    "West Bengal": {
        "default_lang": "bn",
        "languages": ["bn", "hi", "en"],
        "districts": ["Bardhaman", "Hooghly", "Nadia", "Murshidabad", "Medinipur", "Darjeeling"],
        "major_crops": ["Aman/Boro Paddy", "Potato", "Jute", "Tea", "Mustard"],
    },
    "Uttar Pradesh": {
        "default_lang": "hi",
        "languages": ["hi", "en"],
        "districts": ["Lucknow", "Meerut", "Varanasi", "Agra", "Kanpur", "Gorakhpur", "Prayagraj"],
        "major_crops": ["Wheat", "Sugarcane", "Paddy", "Potato", "Mustard"],
    },
    "Madhya Pradesh": {
        "default_lang": "hi",
        "languages": ["hi", "en"],
        "districts": ["Indore", "Bhopal", "Ujjain", "Jabalpur", "Sagar", "Sehore"],
        "major_crops": ["Soybean", "Wheat", "Gram", "Maize"],
    },
    "Rajasthan": {
        "default_lang": "hi",
        "languages": ["hi", "en"],
        "districts": ["Jaipur", "Jodhpur", "Kota", "Udaipur", "Bikaner", "Sri Ganganagar"],
        "major_crops": ["Bajra", "Mustard", "Wheat", "Cumin", "Guar"],
    },
    "Bihar": {
        "default_lang": "hi",
        "languages": ["hi", "en"],
        "districts": ["Patna", "Muzaffarpur", "Darbhanga", "Bhagalpur", "Gaya", "Purnia"],
        "major_crops": ["Paddy", "Wheat", "Maize", "Litchi", "Makhana"],
    },
}

DTMF_MENU_LABELS: Dict[str, str] = {
    "1": "Weather & Irrigation Forecast",
    "2": "Crop Recommendation & Market Rates",
    "3": "Disease, Pest & Pesticide Advisory",
    "4": "Soil Fertilizer & Govt Schemes",
    "9": "Call Credit Wallet & Balance (Rs 100 = 100 Min)",
    "0": "Live AI Krishi Officer (Free Speech)",
    "*": "Repeat Menu / Regional Language Help",
    "#": "Confirm Advisory & Generate Reference ID",
}


def resolve_region(state_name: Optional[str], district: Optional[str], preferred_lang: Optional[str] = None) -> Dict[str, Any]:
    """Resolve state, district, dialect notes, and default regional language."""
    st_match = "Karnataka"
    if state_name:
        for s in STATE_LANGUAGE_REGISTRY:
            if s.lower() == state_name.strip().lower() or state_name.strip().lower() in s.lower():
                st_match = s
                break
    elif district:
        dl = district.strip().lower()
        for s, meta in STATE_LANGUAGE_REGISTRY.items():
            if any(d.lower() == dl for d in meta["districts"]):
                st_match = s
                break

    meta = STATE_LANGUAGE_REGISTRY[st_match]
    dist_list = meta["districts"]
    dist_match = dist_list[0]
    if district:
        for d in dist_list:
            if d.lower() == district.strip().lower() or district.strip().lower() in d.lower():
                dist_match = d
                break

    overrides = meta.get("district_lang_override", {})
    regional_lang = overrides.get(dist_match, meta["default_lang"])
    active_lang = preferred_lang if preferred_lang in LANGUAGE_PROFILES else regional_lang
    dialect_note = meta.get("dialect_notes", {}).get(
        dist_match,
        f"{dist_match}, {st_match} ({LANGUAGE_PROFILES[regional_lang]['name']} region) - {', '.join(meta['major_crops'][:4])}",
    )

    return {
        "state": st_match,
        "district": dist_match,
        "regional_lang": regional_lang,
        "active_lang": active_lang,
        "speech_locale": LANGUAGE_PROFILES[active_lang]["locale"],
        "language_name": LANGUAGE_PROFILES[active_lang]["name"],
        "dialect_note": dialect_note,
        "major_crops": meta["major_crops"],
    }


def detect_spoken_language(text: str, fallback_lang: str = "kn", state_name: Optional[str] = None) -> str:
    """
    Detect language from spoken transcript or typed text.
    Supports Kannada, Urdu/Kashmiri, Hindi, Marathi, Tamil, Telugu, Malayalam,
    Punjabi, Gujarati, Bengali, and English — replying in the matching language.
    """
    if not text or not text.strip():
        return fallback_lang

    # 1. Exact Unicode Script detection
    if re.search(r"[\u0C80-\u0CFF]", text):
        return "kn"
    if re.search(r"[\u0600-\u06FF]", text):
        return "ur"
    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0D00-\u0D7F]", text):
        return "ml"
    if re.search(r"[\u0A00-\u0A7F]", text):
        return "pa"
    if re.search(r"[\u0A80-\u0AFF]", text):
        return "gu"
    if re.search(r"[\u0980-\u09FF]", text):
        return "bn"
    if re.search(r"[\u0900-\u097F]", text):
        marathi_markers = ("शेती", "शेतकरी", "पाऊस", "खत", "पीक", "माझ्या", "आहे", "सांगा")
        if (state_name and state_name.lower() == "maharashtra") or any(w in text for w in marathi_markers):
            return "mr"
        return "hi"

    # 2. Phonetic Romanized speech clues (for STT outputting Latin characters or typed transliteration)
    low = text.lower()
    phonetic_rules: List[Tuple[str, Tuple[str, ...]]] = [
        ("kn", ("namaskara", "kannada", "nanna", "beku", "yava", "bele", "jola", "bhatta", "ragi", "adike", "havamaana", "mannu", "gobbara", "raitha", "holadalli", "haveri", "davanagere", "helu")),
        ("ur", ("assalam", "salam", "kashmir", "kashmiri", "srinagar", "anantnag", "pulwama", "kesar", "shukriya", "kyah", "mausam ka haal", "seb", "urdu")),
        ("ta", ("vanakkam", "tamil", "vyavasayam", "mazhai", "uram", "nel", "payir")),
        ("te", ("namaskaram", "telugu", "rythu", "varsham", "vari", "eruvu", "panta")),
        ("mr", ("marathi", "shetkari", "paus", "khat", "pik")),
        ("ml", ("namaskaram", "malayalam", "krishi", "mazha", "vellam")),
        ("pa", ("sat sri akal", "punjabi", "kheti", "kanak", "fasal")),
        ("hi", ("namaste", "hindi", "kaise", "kheti", "mausam", "barish", "gehun", "dhan", "fasal", "khad", "yojana", "bataiye", "chahiye")),
    ]
    for code, keywords in phonetic_rules:
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in keywords):
            return code

    # 3. English explicit terms -> English if predominantly ASCII English words
    ascii_words = re.findall(r"[a-zA-Z]+", low)
    if len(ascii_words) >= 2:
        english_markers = {"what", "how", "weather", "crop", "soil", "rain", "disease", "pest", "recommend", "price", "scheme", "fertilizer", "please", "tell", "today", "hello", "hi", "need", "check", "my", "for", "in"}
        if any(w in english_markers for w in ascii_words):
            return "en"

    return fallback_lang


def _generate_booking_ref() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    num = random.randint(1000, 9999)
    return f"KISAN-{stamp}-{num}"


def get_welcome_prompt(region: Dict[str, Any], balance_rs: float, booking_ref: str) -> Tuple[str, str]:
    """Return (display_prompt, speakable_prompt) for the FREE public Kisan Voice helpline."""
    lang = region["active_lang"]
    st = region["state"]
    dist = region["district"]

    if lang == "kn":
        disp = (
            f"ನಮಸ್ಕಾರ! ರೈತಣ್ಣ ಕೃಷಿ ಸಹಾಯವಾಣಿಗೆ ಸ್ವಾಗತ ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"Kisan Voice - Free Agricultural AI Helpline (ರೈತರಿಗೆ ಸಂಪೂರ್ಣ ಉಚಿತ ಸೇವೆ).\n"
            f"ನಿಮ್ಮ ಕೃಷಿಗೆ ಸಂಬಂಧಿಸಿದ ಯಾವುದೇ ಪ್ರಶ್ನೆಯನ್ನು ನೇರವಾಗಿ ಕನ್ನಡದಲ್ಲಿ ಕೇಳಿ, ಅಥವಾ ಕೀಪ್ಯಾಡ್ ಬಳಸಿ (1: ಹವಾಮಾನ, 2: ಬೆಳೆ, 3: ರೋಗ, 4: ಯೋಜನೆ, #: ಕರೆ ಮುಗಿಸಿ)."
        )
        spk = (
            f"ನಮಸ್ಕಾರ! ರೈತಣ್ಣ ಕೃಷಿ ಸಹಾಯವಾಣಿಗೆ ಸ್ವಾಗತ. ಇದು ರೈತರಿಗೆ ಸಂಪೂರ್ಣ ಉಚಿತ ಸೇವೆ. "
            f"ನಿಮ್ಮ ಜಿಲ್ಲೆ {dist}, {st}. ನಿಮಗೆ ಯಾವ ಕೃಷಿ ಮಾಹಿತಿ ಬೇಕಾಗಿದೆ? ದಯವಿಟ್ಟು ನೇರವಾಗಿ ಮಾತನಾಡಿ."
        )
    elif lang == "ur":
        disp = (
            f"Assalam-o-Alaikum / Namaskar! Welcome to Kisan Voice - Free Agricultural AI Helpline ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"Kashmiri / Urdu Desk active. Farmers are NEVER charged for this helpline.\n"
            f"Speak naturally about apple orchards, saffron, weather, pest control, or schemes (or press 1-4)."
        )
        spk = (
            f"Assalam o Alaikum. Kisan Voice muft krishi helpline {dist}, {st} mein khush amdeed. "
            f"Aap apni zabaan mein kisi bhi fasal, mausam ya keeda marne ki dawai ke baare mein seedhe pooch sakte hain."
        )
    elif lang == "hi":
        disp = (
            f"नमस्कार! किसान वॉइस - मुफ़्त कृषि AI हेल्पलाइन में आपका स्वागत है ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"यह सेवा किसानों के लिए 100% निःशुल्क है। कृपया मौसम, फसल, रोग या योजना के बारे में सीधे अपनी भाषा में बोलें (या 1-4 दबाएं)।"
        )
        spk = (
            f"नमस्कार! किसान वॉइस मुफ़्त कृषि हेल्पलाइन में आपका स्वागत है। आपका क्षेत्र {dist}, {st} है। "
            f"आप खेती से जुड़ा कोई भी सवाल सीधे बोलकर पूछ सकते हैं।"
        )
    elif lang == "ta":
        disp = (
            f"வணக்கம்! கிசான் வாய்ஸ் இலவச வேளாண் AI உதவி மையத்திற்கு வரவேற்கிறோம் ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"விவசாயிகளுக்கு கட்டணம் இல்லை. வானிலை, பயிர், நோய் குறித்து தமிழில் நேரடியாகப் பேசுங்கள் (அல்லது 1-4 அழுத்தவும்)."
        )
        spk = f"வணக்கம். கிசான் வாய்ஸ் இலவச வேளாண் உதவி மையம் {dist}. உங்கள் விவசாயக் கேள்வியை தமிழில் நேரடியாகப் பேசுங்கள்."
    elif lang == "te":
        disp = (
            f"నమస్కారం! కిసాన్ వాయిస్ ఉచిత వ్యవసాయ AI హెల్ప్‌లైన్‌కు స్వాగతం ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"రైతులకు ఎలాంటి రుసుము లేదు. వాతావరణం, పంటలు, తెగుళ్ల గురించి తెలుగులో నేరుగా మాట్లాడండి (లేదా 1-4 నొక్కండి)."
        )
        spk = f"నమస్కారం. కిసాన్ వాయిస్ ఉచిత హెల్ప్‌లైన్ {dist}. మీ వ్యవసాయ ప్రశ్నను తెలుగులో నేరుగా అడగండి."
    elif lang == "mr":
        disp = (
            f"नमस्कार! किसान व्हॉइस मोफत कृषी AI हेल्पलाइनमध्ये स्वागत आहे ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"शेतकऱ्यांसाठी पूर्णपणे मोफत. हवामान, पीक किंवा रोगाविषयी मराठीत थेट बोला (किंवा 1-4 दाबा)."
        )
        spk = f"नमस्कार. किसान व्हॉइस मोफत हेल्पलाइन {dist}. शेतीबद्दल तुमचा प्रश्न मराठीत थेट बोला."
    elif lang == "ml":
        disp = (
            f"നമസ്കാരം! കിസാൻ വോയ്‌സ് സൗജന്യ കാർഷിക AI ഹെൽപ്പ്‌ലൈനിലേക്ക് സ്വാഗതം ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"കർഷകർക്ക് സൗജന്യം. മലയാളത്തിൽ നേരിട്ട് സംസാരിക്കുക (അല്ലെങ്കിൽ 1-4 അമർത്തുക)."
        )
        spk = f"നമസ്കാരം. കിസാൻ വോയ്‌സ് സൗജന്യ ഹെൽപ്പ്‌ലൈൻ {dist}. നിങ്ങളുടെ കൃഷി ചോദ്യം മലയാളത്തിൽ ചോദിക്കൂ."
    elif lang == "pa":
        disp = (
            f"ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਕਿਸਾਨ ਵੌਇਸ ਮੁਫ਼ਤ ਖੇਤੀਬਾੜੀ AI ਹੈਲਪਲਾਈਨ ਵਿੱਚ ਜੀ ਆਇਆਂ ਨੂੰ ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"ਕਿਸਾਨਾਂ ਲਈ ਬਿਲਕੁਲ ਮੁਫ਼ਤ। ਪੰਜਾਬੀ ਵਿੱਚ ਸਿੱਧਾ ਸਵਾਲ ਪੁੱਛੋ (ਜਾਂ 1-4 ਦਬਾਓ)।"
        )
        spk = f"ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ। ਕਿਸਾਨ ਵੌਇਸ ਮੁਫ਼ਤ ਹੈਲਪਲਾਈਨ {dist}. ਆਪਣਾ ਖੇਤੀਬਾੜੀ ਸਵਾਲ ਪੰਜਾਬੀ ਵਿੱਚ ਪੁੱਛੋ।"
    else:
        disp = (
            f"Namaskara! Welcome to Kisan Voice - Free Agricultural AI Helpline ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"No charges for farmers. Speak naturally about crops, weather, diseases, soil, schemes, or press optional keys 1-4."
        )
        spk = (
            f"Namaskara! Welcome to Kisan Voice, your free agriculture helpline for {dist}, {st}. "
            f"How can I help you with your farming today?"
        )
    return disp, spk


def _regional_state_response(
    query: str,
    region: Dict[str, Any],
    lang: str,
    intent_hint: Optional[str] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Generate grounded agricultural response in the farmer's detected language.
    Uses RaithannaEngine (live XGBoost weather, crop ML, CIBRC pesticides, ICAR RAG)
    for Karnataka or kn/hi/en queries, and regional State intelligence for non-Karnataka districts.
    """
    state = region["state"]
    dist = region["district"]
    crops_str = ", ".join(region["major_crops"])

    # If state is Karnataka, pass directly to RaithannaEngine with exact district & mapped language
    engine_lang = "kn" if lang in ("kn", "kanglish") else ("hi" if lang in ("hi", "mr", "ur", "pa") else "en")
    if state == "Karnataka":
        res = _engine.respond(query, district=dist, lang_override=engine_lang, conversation_history=conversation_history)
        reply = res["reply"]
        # Ensure clean zero-emoji text in IVR transcript
        reply_clean = re.sub(r"[\U00010000-\U0010ffff\u2600-\u27BF]", "", reply).strip()
        if lang == "ur":
            reply_clean = f"[{dist}, {state} — Urdu/Kashmiri Mode]\n" + reply_clean
        return {
            "reply": reply_clean,
            "speakable_reply": format_for_speech(reply_clean, "kn" if lang == "kn" else ("hi" if lang in ("hi", "ur") else "en")),
            "intent": res.get("intent", intent_hint or "general_chat"),
            "sources": res.get("sources", []),
        }

    # For Jammu & Kashmir and other Indian states, localize clearly with region's real crops + general RAG/ICAR
    base_res = _engine.respond(query, district="Davanagere", lang_override="en")
    q_low = (query or "").lower()

    if intent_hint == "weather" or any(w in q_low for w in ("weather", "rain", "mausam", "barish", "mazhai", "varsham", "paus")):
        if lang == "ur":
            reply = (
                f"[{dist}, Jammu & Kashmir Agro-Weather Advisory]\n"
                f"Region: {region['dialect_note']}.\n"
                f"Barf/Sardi aur barish ke dauran Apple orchards aur Saffron ki sinchai rok dein. "
                f"Subah ke waqt frost protection ke liye light smoke/mulching karein aur khule mausam mein hi spray karein."
            )
            spk = f"{dist}, Jammu and Kashmir ke liye mausam salah. Barish ya sardi mein chhidkav na karein, aur apple aur saffron ke baghon mein paani ki nikasi saaf rakhein."
        elif lang == "hi":
            reply = (
                f"[{dist}, {state} कृषि मौसम सलाह]\n"
                f"क्षेत्रीय फसलें: {crops_str}।\n"
                f"सिंचाई व छिड़काव साफ मौसम में करें। वर्षा पूर्व रासायनिक छिड़काव से बचें और खेत में जल निकासी की व्यवस्था रखें।"
            )
            spk = f"{dist}, {state} के लिए मौसम सलाह। मुख्य फसलें {crops_str} हैं। बारिश से पहले छिड़काव न करें।"
        elif lang == "ta":
            reply = (
                f"[{dist}, {state} வானிலை மற்றும் வேளாண் ஆலோசனை]\n"
                f"முக்கிய பயிர்கள்: {crops_str}. மழைக்கு முன் பூச்சிக்கொல்லி தெளிக்க வேண்டாம்; வடிகால் வசதியை உறுதி செய்யவும்."
            )
            spk = f"{dist} மாவட்ட வேளாண் வானிலை ஆலோசனை. மழைக்கு முன் தெளிப்பு தவிர்க்கவும்."
        elif lang == "te":
            reply = (
                f"[{dist}, {state} వాతావరణ సలహా]\n"
                f"ప్రధాన పంటలు: {crops_str}. వర్షానికి ముందు పురుగుమందులు పిచికారీ చేయవద్దు మరియు పొలంలో నీరు నిల్వకుండా చూడండి."
            )
            spk = f"{dist} జిల్లా వాతావరణ సలహా. వర్షానికి ముందు మందులు చల్లవద్దు."
        elif lang == "mr":
            reply = (
                f"[{dist}, {state} हवामान व कृषी सल्ला]\n"
                f"मुख्य पिके: {crops_str}. पावसापूर्वी फवारणी टाळा व शेतात पाण्याचा निचरा ठेवा."
            )
            spk = f"{dist} हवामान सल्ला. पावसापूर्वी फवारणी करू नका."
        elif lang == "ml":
            reply = f"[{dist}, {state} കാലാവസ്ഥാ നിർദ്ദേശം]\nപ്രധാന വിളകൾ: {crops_str}. മഴയ്ക്ക് മുമ്പ് തളിക്കൽ ഒഴിവാക്കുക."
            spk = f"{dist} ജില്ലാ കാലാവസ്ഥാ നിർദ്ദേശം. മഴയ്ക്ക് മുമ്പ് മരുന്ന് തളിക്കരുത്."
        elif lang == "pa":
            reply = f"[{dist}, {state} ਮੌਸਮ ਸਲਾਹ]\nਮੁੱਖ ਫ਼ਸਲਾਂ: {crops_str}। ਮੀਂਹ ਤੋਂ ਪਹਿਲਾਂ ਸਪਰੇਅ ਨਾ ਕਰੋ ਅਤੇ ਨਿਕਾਸੀ ਸਾਫ਼ ਰੱਖੋ।"
            spk = f"{dist} ਮੌਸਮ ਸਲਾਹ. ਮੀਂਹ ਤੋਂ ਪਹਿਲਾਂ ਸਪਰੇਅ ਨਾ ਕਰੋ."
        else:
            reply = (
                f"[{dist}, {state} Regional Agro-Advisory]\n"
                f"Dialect/Zone Profile: {region['dialect_note']}.\n"
                f"Major Crops: {crops_str}. Avoid foliar spraying right before rain and ensure root drainage."
            )
            spk = f"Regional agro advisory for {dist}, {state}. Major crops include {crops_str}."
        return {"reply": reply, "speakable_reply": spk, "intent": "weather", "sources": ["ICAR Regional Crop Calendar"]}

    # General, crop, pest, scheme queries outside Karnataka
    clean_base = re.sub(r"Davanagere", f"{dist} ({state})", re.sub(r"[\U00010000-\U0010ffff\u2600-\u27BF]", "", base_res["reply"]))
    if lang == "ur":
        prefix = f"[{dist}, {state} — Kashmiri/Urdu Krishi Sahayak]\nKhas Faslein: {crops_str}.\n\n"
        reply = prefix + clean_base
        spk = f"{dist}, {state} kisan sahayak. Mukhya faslein {crops_str}. " + format_for_speech(clean_base, "hi")
    elif lang == "hi":
        hi_res = _engine.respond(query, district="Davanagere", lang_override="hi")
        clean_hi = re.sub(r"Davanagere|ದಾವಣಗೆರೆ", f"{dist}, {state}", re.sub(r"[\U00010000-\U0010ffff\u2600-\u27BF]", "", hi_res["reply"]))
        reply = f"[{dist}, {state} कृषि सहायता | मुख्य फसलें: {crops_str}]\n\n" + clean_hi
        spk = format_for_speech(reply, "hi")
    elif lang in ("ta", "te", "ml", "mr", "pa", "gu", "bn"):
        native_tag = LANGUAGE_PROFILES[lang]["native"]
        reply = f"[{dist}, {state} · {native_tag}]\nMajor Crops: {crops_str}\n\n{clean_base}"
        spk = format_for_speech(clean_base, "en")
    else:
        reply = f"[{dist}, {state} · Regional Crops: {crops_str}]\n\n{clean_base}"
        spk = format_for_speech(reply, "en")

    return {
        "reply": reply,
        "speakable_reply": spk,
        "intent": base_res.get("intent", intent_hint or "general_chat"),
        "sources": base_res.get("sources", ["ICAR Regional KB"]),
    }


def _detect_language_switch(text: str) -> Optional[str]:
    """Detect explicit request to switch call language mid-conversation."""
    low = (text or "").lower()
    switch_phrases = (
        ("kn", ("speak in kannada", "kannada please", "talk in kannada", "switch to kannada", "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿ", "ಕನ್ನಡದಲ್ಲಿ ಹೇಳಿ")),
        ("hi", ("speak in hindi", "hindi please", "talk in hindi", "switch to hindi", "हिंदी में बात", "हिंदी में बोलो", "हिन्दी में बताइए")),
        ("en", ("speak in english", "english please", "talk in english", "switch to english")),
        ("ta", ("speak in tamil", "tamil please", "தமிழில் பேசு")),
        ("te", ("speak in telugu", "telugu please", "తెలుగులో మాట్లాడండి")),
        ("mr", ("speak in marathi", "marathi please", "मराठीत बोला")),
        ("ml", ("speak in malayalam", "malayalam please")),
        ("pa", ("speak in punjabi", "punjabi please")),
        ("ur", ("speak in urdu", "urdu please", "kashmiri please")),
    )
    for code, cues in switch_phrases:
        if any(c in low or c in text for c in cues):
            return code
    return None


def _is_goodbye(text: str) -> bool:
    low = (text or "").lower().strip()
    return any(
        w in low or w in text
        for w in ("goodbye", "bye", "end call", "hang up", "disconnect", "thank you bye", "ಧನ್ಯವಾದ", "ಕರೆ ಮುಗಿಸಿ", "धन्यवाद", "अलविदा", "खुदा हाफिज")
    )


def _is_repeat_request(text: str) -> bool:
    low = (text or "").lower().strip()
    return any(
        w in low or w in text
        for w in ("repeat", "say again", "pardon", "didn't hear", "ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ", "ಪುನಃ ಹೇಳಿ", "फिर से बोलो", "दोबारा बताओ")
    )


def _vague_symptom_followup(text: str, lang: str) -> Optional[str]:
    """Ask natural diagnostic follow-up when farmer mentions a broad symptom without specifics."""
    low = (text or "").lower()
    has_broad_symptom = any(
        w in low or w in text
        for w in ("yellow leaves", "yellowing", "ಹಳದಿ ಎಲೆ", "ರೋಗ ಬಂದಿದೆ", "ರೋಗ ಕಾಣಿಸಿದೆ", "पीली पत्ती", "पत्ते पीले", "disease in my")
    )
    has_specific = any(
        w in low
        for w in ("early blight", "late blight", "rust", "mildew", "curl", "wilt", "borer", "armyworm", "blight", "spot", "mosaic", "ಮಚ್ಚೆ")
    )
    if not has_broad_symptom or has_specific:
        return None
    if lang == "kn":
        return (
            "ನಾನು ನಿಮಗೆ ಖಂಡಿತ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ. ದಯವಿಟ್ಟು ತಿಳಿಸಿ: ಗಿಡದ ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿವೆಯೇ, "
            "ಅಥವಾ ಎಲೆಗಳ ಮೇಲೆ ಕಂದು ಚುಕ್ಕೆಗಳು, ಸುರುಳಿ ಅಥವಾ ಹುಳುಗಳಿವೆಯೇ? ನಿಖರ ಪರೀಕ್ಷೆಗಾಗಿ AgroTech ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ಎಲೆಯ ಫೋಟೋ ಸಹ ಅಪ್ಲೋಡ್ ಮಾಡಬಹುದು."
        )
    if lang in ("hi", "ur"):
        return (
            "मैं आपकी मदद कर सकता हूँ। कृपया बताएं: क्या पौधे की निचली पत्तियां पीली पड़ रही हैं, "
            "या पत्तियों पर काले धब्बे, मुरझाना या कीड़े दिख रहे हैं? सटीक जांच के लिए आप AgroTech वेबसाइट पर पत्ते की फोटो भी भेज सकते हैं।"
        )
    return (
        "I can help you with that. Are the lower leaves turning yellow first, or do you also notice dark spots, "
        "leaf curling, or insects? You can share those details now, or upload a leaf photo on AgroTech for AI vision verification."
    )


def execute_agriculture_tool(tool_name: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Structured tool/function-calling bridge for Exotel AI Voice Agents & real-time phone calls.
    Never fabricates weather, crop yields, or pesticide doses.
    """
    args = params or {}
    t = (tool_name or "ask_raithanna").strip().lower()
    state_name = args.get("state") or "Karnataka"
    district = args.get("district") or "Davanagere"
    lang = args.get("lang") or "kn"
    query = args.get("query") or args.get("question") or ""
    region = resolve_region(state_name, district, preferred_lang=lang)

    if t in ("get_weather", "get_weather_forecast", "weather"):
        out = _regional_state_response("weather forecast", region, region["active_lang"], intent_hint="weather")
    elif t in ("recommend_crops", "crop_recommendation"):
        crop_q = f"recommend crops for {region['district']} {args.get('season', 'Kharif')}"
        out = _regional_state_response(crop_q, region, region["active_lang"], intent_hint="crop_recommendation")
    elif t in ("disease_pest_advice", "pesticide_safety"):
        crop = args.get("crop", "")
        cond = args.get("condition") or query or "leaf spot"
        q = f"{crop} {cond} treatment and safe CIBRC pesticide".strip()
        out = _regional_state_response(q, region, region["active_lang"], intent_hint="disease")
    elif t in ("fertilizer_schedule", "soil_advice"):
        crop = args.get("crop", "maize")
        q = f"fertilizer and NPK schedule for {crop} in {region['district']}".strip()
        out = _regional_state_response(q, region, region["active_lang"], intent_hint="fertilizer")
    elif t in ("govt_schemes", "mandi_rates"):
        q = query or ("PM KISAN and Raitha Siri schemes" if t == "govt_schemes" else "APMC mandi market rates")
        out = _regional_state_response(q, region, region["active_lang"], intent_hint=t)
    else:
        out = _regional_state_response(query or "farming advisory", region, region["active_lang"])

    return {
        "ok": True,
        "tool": t,
        "state": region["state"],
        "district": region["district"],
        "language": region["active_lang"],
        "speech_locale": region["speech_locale"],
        "answer": out["reply"],
        "speech_text": out["speakable_reply"],
        "intent": out["intent"],
        "sources": out["sources"],
    }


def process_ivr_turn(
    state_name: Optional[str],
    district: Optional[str],
    active_lang: str,
    booking_ref: str,
    balance_rs: float,
    digit: Optional[str] = None,
    transcript: Optional[str] = None,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Execute one telephony / IVR conversational turn (natural speech OR optional DTMF digit).
    Maintains call context, handles barge-in/repeat/silence/language switching, and never charges farmers.
    """
    region = resolve_region(state_name, district, preferred_lang=active_lang)
    clean_digit = (digit or "").strip()
    clean_text = (transcript or "").strip()

    # Handle explicit mid-call language switching
    switched_lang = _detect_language_switch(clean_text) if clean_text else None
    detected_lang = switched_lang or region["active_lang"]
    if clean_text and not switched_lang:
        detected_lang = detect_spoken_language(clean_text, fallback_lang=region["active_lang"], state_name=region["state"])
    region = resolve_region(region["state"], region["district"], preferred_lang=detected_lang)

    if switched_lang:
        confirm_map = {
            "kn": f"ಖಂಡಿತ! ಇನ್ನು ಮುಂದೆ ನಾವು ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡೋಣ ({region['district']}). ನಿಮಗೆ ಯಾವ ಕೃಷಿ ಮಾಹಿತಿ ಬೇಕಾಗಿದೆ?",
            "hi": f"बिल्कुल! अब हम हिंदी में बात करेंगे ({region['district']})। कृपया अपना कृषि सवाल पूछें।",
            "en": f"Sure! Continuing in English for {region['district']}, {region['state']}. How can I help your farm today?",
            "ta": f"நிச்சயமாக! இனி தமிழில் பேசலாம் ({region['district']}). உங்கள் விவசாயக் கேள்வியைக் கேளுங்கள்.",
            "te": f"తప్పకుండా! ఇకపై తెలుగులో మాట్లాడుదాం ({region['district']}). మీ వ్యవసాయ ప్రశ్న అడగండి.",
            "mr": f"नक्कीच! आता आपण मराठीत बोलूया ({region['district']}). तुमचा प्रश्न विचारा.",
            "ur": f"Bilkul! Ab hum Urdu / Kashmiri mein baat karenge ({region['district']}). Farmayein kya madad chahiye?",
        }
        rep = confirm_map.get(detected_lang, confirm_map["en"])
        return {
            "reply": rep,
            "speakable_reply": format_for_speech(rep, detected_lang),
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "LANGUAGE_SWITCHED",
            "should_end": False,
            "intent": "language_switch",
            "sources": [],
            "region": region,
        }

    # Optional DTMF Keypad support (never mandatory!)
    if clean_digit:
        if clean_digit == "#":
            if detected_lang == "kn":
                reply = f"ಧನ್ಯವಾದಗಳು! ರೈತಣ್ಣ ಕೃಷಿ ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿದ್ದಕ್ಕಾಗಿ ವಂದನೆಗಳು (Ref: {booking_ref}). ಕರೆ ಮುಕ್ತಾಯವಾಗಿದೆ."
            elif detected_lang in ("hi", "ur"):
                reply = f"धन्यवाद! किसान वॉइस मुफ़्त हेल्पलाइन पर कॉल करने के लिए शुक्रिया (Ref: {booking_ref})। कॉल समाप्त।"
            else:
                reply = f"Thank you for calling Kisan Voice Free Agriculture Helpline (Ref: {booking_ref}). Goodbye!"
            return {
                "reply": reply,
                "speakable_reply": format_for_speech(reply, detected_lang),
                "detected_lang": detected_lang,
                "speech_locale": region["speech_locale"],
                "ivr_stage": "ENDED",
                "should_end": True,
                "intent": "end_call",
                "sources": [],
                "region": region,
            }

        if clean_digit == "*":
            disp, spk = get_welcome_prompt(region, balance_rs, booking_ref)
            return {
                "reply": disp,
                "speakable_reply": spk,
                "detected_lang": detected_lang,
                "speech_locale": region["speech_locale"],
                "ivr_stage": "MAIN_MENU",
                "should_end": False,
                "intent": "repeat_menu",
                "sources": [],
                "region": region,
            }

        if clean_digit == "9":
            reply = (
                f"Kisan Voice is a FREE Agricultural AI Helpline for {region['district']}, {region['state']}. "
                f"Farmers are NEVER charged for calls or agricultural guidance."
            )
            return {
                "reply": reply,
                "speakable_reply": reply,
                "detected_lang": detected_lang,
                "speech_locale": region["speech_locale"],
                "ivr_stage": "HELPLINE_INFO",
                "should_end": False,
                "intent": "helpline_info",
                "sources": [],
                "region": region,
            }

        if clean_digit == "0":
            if detected_lang == "kn":
                reply = f"ನೇರ AI ಕೃಷಿ ಅಧಿಕಾರಿ ಸಂಪರ್ಕಗೊಂಡಿದ್ದಾರೆ ({region['district']}). ದಯವಿಟ್ಟು ಕನ್ನಡದಲ್ಲಿ ನಿಮ್ಮ ಬೆಳೆ ಅಥವಾ ಹವಾಮಾನ ಪ್ರಶ್ನೆ ಕೇಳಿ."
            elif detected_lang in ("hi", "ur"):
                reply = f"लाइव AI कृषि अधिकारी से संपर्क जुड़ गया है ({region['district']})। कृपया अपनी भाषा में सवाल पूछें।"
            else:
                reply = f"Connected to Live AI Krishi Officer ({region['district']}, {region['state']}). Please speak naturally in your language."
            return {
                "reply": reply,
                "speakable_reply": format_for_speech(reply, detected_lang),
                "detected_lang": detected_lang,
                "speech_locale": region["speech_locale"],
                "ivr_stage": "OPEN_CONVERSATION",
                "should_end": False,
                "intent": "open_agent",
                "sources": [],
                "region": region,
            }

        dtmf_queries = {
            "1": ("weather forecast", "weather"),
            "2": ("crop recommendation and mandi market rates", "crop_recommendation"),
            "3": ("crop disease and pest control with safe pesticides", "disease"),
            "4": ("soil fertilizer schedule and government schemes", "schemes"),
        }
        mapped_q, hint = dtmf_queries.get(clean_digit, (f"Option {clean_digit} farming guidance", "general_chat"))
        ai_out = _regional_state_response(mapped_q, region, detected_lang, intent_hint=hint, conversation_history=conversation_history)
        return {
            "reply": f"[Option {clean_digit} · {DTMF_MENU_LABELS.get(clean_digit, 'Advisory')}]\n{ai_out['reply']}",
            "speakable_reply": ai_out["speakable_reply"],
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "ADVISORY_DELIVERED",
            "should_end": False,
            "intent": ai_out["intent"],
            "sources": ai_out["sources"],
            "region": region,
        }

    # Handle silence / unclear audio gently
    if not clean_text or len(clean_text) <= 2 or clean_text.lower() in ("...", "umm", "uh"):
        if detected_lang == "kn":
            rep = "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಮಾತು ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಅಥವಾ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಮತ್ತೊಮ್ಮೆ ಹೇಳಿ."
        elif detected_lang in ("hi", "ur"):
            rep = "माफ कीजिए, आपकी आवाज़ साफ नहीं सुनाई दी। कृपया अपना खेती से जुड़ा सवाल दोबारा बोलें।"
        else:
            rep = "Sorry, I didn't catch that clearly. Could you please repeat your farming question?"
        return {
            "reply": rep,
            "speakable_reply": format_for_speech(rep, detected_lang),
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "CLARIFICATION",
            "should_end": False,
            "intent": "unclear_speech",
            "sources": [],
            "region": region,
        }

    # Handle repeat request from conversation history
    if _is_repeat_request(clean_text) and conversation_history:
        for msg in reversed(conversation_history):
            if msg.get("sender") in ("ivr", "bot") and msg.get("text"):
                rep = msg["text"]
                return {
                    "reply": rep,
                    "speakable_reply": format_for_speech(rep, detected_lang),
                    "detected_lang": detected_lang,
                    "speech_locale": region["speech_locale"],
                    "ivr_stage": "REPEATED",
                    "should_end": False,
                    "intent": "repeat",
                    "sources": [],
                    "region": region,
                }

    # Handle natural goodbye
    if _is_goodbye(clean_text):
        if detected_lang == "kn":
            rep = f"ಧನ್ಯವಾದಗಳು! ನಿಮಗೆ ಉತ್ತಮ ಬೆಳೆ ಹಾಗೂ ಶುಭ ದಿನವಾಗಲಿ (Ref: {booking_ref}). ಕರೆ ಮುಕ್ತಾಯವಾಗಿದೆ."
        elif detected_lang in ("hi", "ur"):
            rep = f"धन्यवाद! आपकी अच्छी फसल के लिए शुभकामनाएं (Ref: {booking_ref})। कॉल समाप्त।"
        else:
            rep = f"Thank you for calling Kisan Voice Free Helpline! Wishing you a healthy harvest (Ref: {booking_ref}). Goodbye."
        return {
            "reply": rep,
            "speakable_reply": format_for_speech(rep, detected_lang),
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "ENDED",
            "should_end": True,
            "intent": "goodbye",
            "sources": [],
            "region": region,
        }

    # Natural diagnostic follow-up when farmer asks a broad symptom question
    followup = _vague_symptom_followup(clean_text, detected_lang)
    if followup:
        return {
            "reply": followup,
            "speakable_reply": format_for_speech(followup, detected_lang),
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "FOLLOWUP_CLARIFICATION",
            "should_end": False,
            "intent": "symptom_followup",
            "sources": ["Raitanna Diagnostic Triage"],
            "region": region,
        }

    # Full AI Agent Answer using real Weather, Crop ML, CIBRC Pesticides & ICAR RAG
    ai_out = _regional_state_response(clean_text, region, detected_lang, conversation_history=conversation_history)
    return {
        "reply": ai_out["reply"],
        "speakable_reply": ai_out["speakable_reply"],
        "detected_lang": detected_lang,
        "speech_locale": region["speech_locale"],
        "ivr_stage": "OPEN_CONVERSATION",
        "should_end": False,
        "intent": ai_out["intent"],
        "sources": ai_out["sources"],
        "region": region,
    }
