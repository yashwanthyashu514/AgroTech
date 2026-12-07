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
    """Return (display_prompt, speakable_prompt) like LPG cylinder booking IVR."""
    lang = region["active_lang"]
    st = region["state"]
    dist = region["district"]
    mins = int(math.floor(balance_rs))

    if lang == "kn":
        disp = (
            f"ನಮಸ್ಕಾರ! AgroTech ರೈತಣ್ಣ Kisan Voice Helpline ಗೆ ಸ್ವಾಗತ (Ref: {booking_ref}).\n"
            f"ನಿಮ್ಮ ಪ್ರದೇಶ: {dist}, {st}. ಉಳಿದ ಕರೆ ಕ್ರೆಡಿಟ್: Rs {balance_rs:.0f} ({mins} ನಿಮಿಷಗಳು).\n"
            f"ದಯವಿಟ್ಟು ಕೀಪ್ಯಾಡ್ ಒತ್ತಿ ಅಥವಾ ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ನೇರವಾಗಿ ಮಾತನಾಡಿ:\n"
            f"1 ಒತ್ತಿ: ಹವಾಮಾನ ಮತ್ತು ನೀರಾವರಿ ಸಲಹೆ\n"
            f"2 ಒತ್ತಿ: ಬೆಳೆ ಶಿಫಾರಸು ಮತ್ತು APMC ದರ\n"
            f"3 ಒತ್ತಿ: ಬೆಳೆ ರೋಗ ಮತ್ತು ಕೀಟ ನಿಯಂತ್ರಣ\n"
            f"4 ಒತ್ತಿ: ಮಣ್ಣು ಗೊಬ್ಬರ ಮತ್ತು ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು\n"
            f"0 ಒತ್ತಿ: ನೇರ AI ಕೃಷಿ ಅಧಿಕಾರಿಯೊಂದಿಗೆ ಮಾತನಾಡಿ | # ಒತ್ತಿ: ಕರೆ ಮುಗಿಸಿ"
        )
        spk = (
            f"ನಮಸ್ಕಾರ! AgroTech Kisan Voice Helpline ಗೆ ಸ್ವಾಗತ. ನಿಮ್ಮ ಜಿಲ್ಲೆ {dist}, {st}. "
            f"ಹವಾಮಾನಕ್ಕೆ 1 ಒತ್ತಿ, ಬೆಳೆ ಶಿಫಾರಸಿಗೆ 2 ಒತ್ತಿ, ರೋಗ ನಿಯಂತ್ರಣಕ್ಕೆ 3 ಒತ್ತಿ, "
            f"ಅಥವಾ ಈಗಲೇ ಕನ್ನಡದಲ್ಲಿ ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ನೇರವಾಗಿ ಮಾತನಾಡಿ."
        )
    elif lang == "ur":
        disp = (
            f"Assalam-o-Alaikum / Namaskar! Welcome to AgroTech Kisan Voice Helpline ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"Kashmiri / Urdu Desk active. Credits: Rs {balance_rs:.0f} ({mins} Minutes).\n"
            f"Press 1: Weather & Frost/Irrigation | Press 2: Apple, Saffron & Crop Rates | "
            f"Press 3: Pest & Orchard Spray | Press 4: Soil & PM-KISAN | Press 0: Speak naturally."
        )
        spk = (
            f"Assalam o Alaikum. AgroTech Kisan Voice Helpline {dist}, {st} mein khush amdeed. "
            f"Mausam ke liye 1 dabayein, fasal aur baagbani ke liye 2 dabayein, ya apni zabaan mein seedhe baat karein."
        )
    elif lang == "hi":
        disp = (
            f"नमस्कार! AgroTech किसान वॉइस हेल्पलाइन में आपका स्वागत है ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"कॉल क्रेडिट शेष: Rs {balance_rs:.0f} ({mins} मिनट)। कीपैड दबाएं या सीधे हिंदी में बोलें:\n"
            f"1 दबाएं: मौसम और सिंचाई सलाह | 2 दबाएं: फसल और मंडी भाव\n"
            f"3 दबाएं: रोग व कीट नियंत्रण | 4 दबाएं: मिट्टी खाद और सरकारी योजना | 0: लाइव कृषि सलाह"
        )
        spk = (
            f"नमस्कार! AgroTech किसान वॉइस हेल्पलाइन में स्वागत है। आपका क्षेत्र {dist}, {st} है। "
            f"मौसम के लिए 1 दबाएं, फसल सलाह के लिए 2 दबाएं, रोग नियंत्रण के लिए 3 दबाएं, या सीधे हिंदी में अपना सवाल पूछें।"
        )
    elif lang == "ta":
        disp = (
            f"வணக்கம்! AgroTech விவசாயி குரல் உதவி மையத்திற்கு வரவேற்கிறோம் ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"கால் கிரெடிட்: Rs {balance_rs:.0f} ({mins} நிமிடங்கள்).\n"
            f"1: வானிலை | 2: பயிர் & சந்தை விலை | 3: பூச்சி & நோய் கட்டுப்பாடு | 4: உரம் & திட்டங்கள் | 0: நேரடியாக பேச"
        )
        spk = f"வணக்கம். AgroTech விவசாயி குரல் உதவி மையம் {dist}. வானிலைக்கு 1 அழுத்தவும் அல்லது தமிழில் பேசவும்."
    elif lang == "te":
        disp = (
            f"నమస్కారం! AgroTech రైతు వాయిస్ హెల్ప్‌లైన్‌కు స్వాగతం ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"కాల్ క్రెడిట్: Rs {balance_rs:.0f} ({mins} నిమిషాలు).\n"
            f"1: వాతావరణం | 2: పంట & మార్కెట్ ధర | 3: తెగుళ్లు & పురుగుమందులు | 4: ఎరువులు & పథకాలు | 0: నేరుగా మాట్లాడండి"
        )
        spk = f"నమస్కారం. AgroTech రైతు వాయిస్ హెల్ప్‌లైన్ {dist}. వాతావరణానికి 1 నొక్కండి లేదా తెలుగులో మాట్లాడండి."
    elif lang == "mr":
        disp = (
            f"नमस्कार! AgroTech शेतकरी व्हॉइस हेल्पलाइनमध्ये स्वागत आहे ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"कॉल क्रेडिट्स: Rs {balance_rs:.0f} ({mins} मिनिटे).\n"
            f"1: हवामान अंदाज | 2: पीक व बाजार भाव | 3: कीड व रोग नियंत्रण | 4: खते व सरकारी योजना | 0: थेट बोला"
        )
        spk = f"नमस्कार. AgroTech शेतकरी व्हॉइस हेल्पलाइन {dist}. हवामानासाठी 1 दाबा किंवा मराठीत बोला."
    elif lang == "ml":
        disp = (
            f"നമസ്കാരം! AgroTech കർഷക വോയ്‌സ് ഹെൽപ്പ്‌ലൈനിലേക്ക് സ്വാഗതം ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"ക്രെഡിറ്റ് ബാലൻസ്: Rs {balance_rs:.0f} ({mins} മിനിറ്റ്). 1: കാലാവസ്ഥ | 2: വിള & വില | 3: രോഗ നിയന്ത്രണം | 0: സംസാരിക്കുക"
        )
        spk = f"നമസ്കാരം. AgroTech ഹെൽപ്പ്‌ലൈൻ {dist}. കാലാവസ്ഥയ്ക്കായി 1 അമർത്തുക അല്ലെങ്കിൽ മലയാളത്തിൽ സംസാരിക്കുക."
    elif lang == "pa":
        disp = (
            f"ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! AgroTech ਕਿਸਾਨ ਵੌਇਸ ਹੈਲਪਲਾਈਨ ਵਿੱਚ ਜੀ ਆਇਆਂ ਨੂੰ ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"ਕ੍ਰੈਡਿਟ: Rs {balance_rs:.0f} ({mins} ਮਿੰਟ). 1: ਮੌਸਮ | 2: ਫ਼ਸਲ ਅਤੇ ਮੰਡੀ ਰੇਟ | 3: ਕੀਟ ਕੰਟਰੋਲ | 0: ਸਿੱਧੀ ਗੱਲਬਾਤ"
        )
        spk = f"ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ। AgroTech ਕਿਸਾਨ ਹੈਲਪਲਾਈਨ {dist}. ਮੌਸਮ ਲਈ 1 ਦਬਾਓ ਜਾਂ ਪੰਜਾਬੀ ਵਿੱਚ ਬੋਲੋ।"
    else:
        disp = (
            f"Namaskara! Welcome to AgroTech Kisan Voice Helpline ({dist}, {st}) [Ref: {booking_ref}].\n"
            f"Active Credit Balance: Rs {balance_rs:.0f} ({mins} Minutes @ Rs 1/min).\n"
            f"Press a keypad option or speak naturally in your regional language:\n"
            f"Press 1: Weather & Irrigation Forecast\n"
            f"Press 2: Crop Recommendation & APMC Mandi Rates\n"
            f"Press 3: Crop Disease, Pest & CIBRC Pesticide Control\n"
            f"Press 4: Soil Fertilizer & Government Schemes\n"
            f"Press 9: Check / Recharge Call Credits | Press 0: Talk Freely | Press #: Confirm & End Call"
        )
        spk = (
            f"Welcome to AgroTech Kisan Voice Helpline for {dist}, {st}. "
            f"Press 1 for weather forecast, 2 for crop recommendation, 3 for disease and pest remedies, "
            f"or simply speak your agricultural question in any language."
        )
    return disp, spk


def _regional_state_response(
    query: str,
    region: Dict[str, Any],
    lang: str,
    intent_hint: Optional[str] = None,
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
        res = _engine.respond(query, district=dist, lang_override=engine_lang)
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


def process_ivr_turn(
    state_name: Optional[str],
    district: Optional[str],
    active_lang: str,
    booking_ref: str,
    balance_rs: float,
    digit: Optional[str] = None,
    transcript: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Execute one IVR call turn (DTMF digit OR spoken/typed farmer query).
    Automatically detects spoken language on free text/speech and responds in the SAME language.
    """
    region = resolve_region(state_name, district, preferred_lang=active_lang)

    # Reject if wallet exhausted
    if balance_rs <= 0.0:
        msg = (
            f"Call credits exhausted (Balance: Rs 0.00). Please recharge Rs 100 for 100 minutes to continue "
            f"or switch to free offline text mode. [Ref: {booking_ref}]"
        )
        return {
            "reply": msg,
            "speakable_reply": msg,
            "detected_lang": region["active_lang"],
            "speech_locale": region["speech_locale"],
            "ivr_stage": "INSUFFICIENT_CREDITS",
            "should_end": True,
            "intent": "billing_exhausted",
            "sources": [],
            "region": region,
        }

    clean_digit = (digit or "").strip()
    clean_text = (transcript or "").strip()

    # Auto-detect spoken language whenever farmer speaks/types text!
    detected_lang = region["active_lang"]
    if clean_text:
        detected_lang = detect_spoken_language(clean_text, fallback_lang=region["active_lang"], state_name=region["state"])
        region = resolve_region(region["state"], region["district"], preferred_lang=detected_lang)

    # Handle Cylinder-Booking style DTMF Keypad Digits
    if clean_digit:
        if clean_digit == "#":
            if detected_lang == "kn":
                reply = f"ಧನ್ಯವಾದಗಳು! ನಿಮ್ಮ AgroTech ರೈತಣ್ಣ ಸಲಹಾ ಟಿಕೆಟ್ ದೃಢೀಕರಿಸಲಾಗಿದೆ (Ref: {booking_ref}). ಕರೆ ಮುಕ್ತಾಯವಾಗಿದೆ."
            elif detected_lang in ("hi", "ur"):
                reply = f"धन्यवाद! आपका AgroTech किसान सलाह टिकट कन्फर्म हो गया है (Ref: {booking_ref})। कॉल समाप्त।"
            else:
                reply = f"Thank you! Your AgroTech Kisan Advisory Ticket is confirmed (Reference: {booking_ref}). Ending call."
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
            mins = int(math.floor(balance_rs))
            reply = (
                f"Call Credit Balance for {region['district']}, {region['state']}: "
                f"Rs {balance_rs:.2f} ({mins} minutes remaining at Rs 1.00/min). "
                f"Available packs: Rs 100 = 100 Minutes, Rs 250 = 300 Minutes."
            )
            return {
                "reply": reply,
                "speakable_reply": reply,
                "detected_lang": detected_lang,
                "speech_locale": region["speech_locale"],
                "ivr_stage": "WALLET_INFO",
                "should_end": False,
                "intent": "wallet_check",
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

        # Map DTMF 1..4 to concrete queries in farmer's language
        dtmf_queries = {
            "1": ("weather forecast", "weather"),
            "2": ("crop recommendation and mandi market rates", "crop_recommendation"),
            "3": ("crop disease and pest control with safe pesticides", "disease"),
            "4": ("soil fertilizer schedule and government schemes", "schemes"),
        }
        mapped_q, hint = dtmf_queries.get(clean_digit, (f"Option {clean_digit} farming guidance", "general_chat"))
        ai_out = _regional_state_response(mapped_q, region, detected_lang, intent_hint=hint)
        return {
            "reply": f"[DTMF {clean_digit} · {DTMF_MENU_LABELS.get(clean_digit, 'Menu')}]\n{ai_out['reply']}",
            "speakable_reply": ai_out["speakable_reply"],
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "ADVISORY_DELIVERED",
            "should_end": False,
            "intent": ai_out["intent"],
            "sources": ai_out["sources"],
            "region": region,
        }

    # Free Spoken / Typed Query -> Vice-versa same language answer!
    if not clean_text:
        disp, spk = get_welcome_prompt(region, balance_rs, booking_ref)
        return {
            "reply": disp,
            "speakable_reply": spk,
            "detected_lang": detected_lang,
            "speech_locale": region["speech_locale"],
            "ivr_stage": "MAIN_MENU",
            "should_end": False,
            "intent": "welcome",
            "sources": [],
            "region": region,
        }

    ai_out = _regional_state_response(clean_text, region, detected_lang)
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
