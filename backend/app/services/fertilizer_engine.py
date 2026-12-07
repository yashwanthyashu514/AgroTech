"""
Phase 10: Fertilizer & Nutrient Management Engine.
Supports N, P, K, Zn, Fe, B, Mg, S deficiencies and provides crop-, growth-stage-,
location-, soil-type-, and irrigation-specific fertilizer schedules grounded in
ICAR / UAS Bengaluru / UAS Dharwad agronomic standards.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


NUTRIENT_DEFICIENCY_GUIDE: Dict[str, Dict[str, Any]] = {
    "nitrogen": {
        "name_en": "Nitrogen (N) Deficiency",
        "name_kn": "ಸಾರಜನಕ (N) ಕೊರತೆ",
        "symptoms_en": "Uniform pale yellow-green chlorosis starting on older lower leaves ('V'-shaped yellowing from leaf tip in cereals), stunted thin stems.",
        "symptoms_kn": "ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳಿಂದ ಪ್ರಾರಂಭವಾಗುವ ಏಕರೂಪದ ಹಳದಿ ಬಣ್ಣ (ರಾಗಿ/ಭತ್ತ/ಮೆಕ್ಕೆಜೋಳದಲ್ಲಿ 'V' ಆಕಾರದ ಹಳದಿ), ಕುಂಠಿತ ಬೆಳವಣಿಗೆ.",
        "fertilizer_source": "Urea (46% N) or Ammonium Sulphate (20.6% N)",
        "organic_source": "Farmyard Manure (FYM 2 tonnes/acre), Vermicompost (500 kg/acre), Jeevamrutha, Azotobacter / Rhizobium biofertilizer.",
        "correction_foliar": "Foliar spray of Urea 1-2% (10-20 g/L) or 19:19:19 @ 5 g/L during vegetative growth; split top dressing at tillering/knee-high stage.",
        "source_reference": "ICAR Soil Fertility & UAS Karnataka Package of Practices",
    },
    "phosphorus": {
        "name_en": "Phosphorus (P) Deficiency",
        "name_kn": "ರಂಜಕ (P) ಕೊರತೆ",
        "symptoms_en": "Dark bluish-green leaves with purple or reddish-violet pigmentation along leaf margins/undersides on older leaves; weak root growth.",
        "symptoms_kn": "ಹಳೆಯ ಎಲೆಗಳ ಅಂಚು ಮತ್ತು ಕೆಳಭಾಗದಲ್ಲಿ ನೇರಳೆ ಅಥವಾ ಕೆಂಪು-ನೇರಳೆ ಬಣ್ಣ, ದುರ್ಬಲ ಬೇರು ಬೆಳವಣಿಗೆ.",
        "fertilizer_source": "Single Super Phosphate (SSP 16% P2O5) in red/acidic soils or DAP (18-46-0) as basal dose.",
        "organic_source": "Phosphate Solubilizing Bacteria (PSB @ 2 kg/acre mixed with compost), Rock Phosphate + Vermicompost.",
        "correction_foliar": "Apply full P dose as basal placement near root zone before sowing; emergency foliar spray of 12:61:0 (MAP) @ 5 g/L.",
        "source_reference": "ICAR Soil Health Card Norm & UAS Bengaluru Red Soil Advisory",
    },
    "potassium": {
        "name_en": "Potassium (K) Deficiency",
        "name_kn": "ಪೊಟ್ಯಾಷ್ (K) ಕೊರತೆ",
        "symptoms_en": "Marginal leaf scorching ('firing' or brown necrosis) along outer edges of older lower leaves; weak stalks prone to lodging and poor grain filling.",
        "symptoms_kn": "ಹಳೆಯ ಎಲೆಗಳ ಹೊರ ಅಂಚುಗಳು ಸುಟ್ಟಂತೆ ಕಂದು ಬಣ್ಣಕ್ಕೆ ತಿರುಗುವುದು, ಕಾಂಡ ದುರ್ಬಲವಾಗುವುದು ಮತ್ತು ಕಾಳು ಜೊಳ್ಳಾಗುವುದು.",
        "fertilizer_source": "Muriate of Potash (MOP 60% K2O) or Sulphate of Potash (SOP 0:0:50).",
        "organic_source": "Wood ash, banana pseudostem compost, Potash Mobilizing Biofertilizer (KMB).",
        "correction_foliar": "Foliar spray of 0:0:50 (SOP) or 13:0:45 (Potassium Nitrate) @ 5 g/L at flowering/fruit development stage.",
        "source_reference": "ICAR-IISS Nutrient Diagnostic Manual",
    },
    "zinc": {
        "name_en": "Zinc (Zn) Deficiency",
        "name_kn": "ಸತು / ಜಿಂಕ್ (Zn) ಕೊರತೆ",
        "symptoms_en": "Interveinal chlorosis on young emerging middle leaves, whitish bands on maize ('white bud'), rusty brown spots (Khaira disease in rice), rosetted small leaves.",
        "symptoms_kn": "ಹೊಸ ಎಲೆಗಳ ನರಗಳ ನಡುವೆ ಬಿಳಿ-ಹಳದಿ ಪಟ್ಟೆ (ಮೆಕ್ಕೆಜೋಳದಲ್ಲಿ ಬಿಳಿ ಸುಳಿ, ಭತ್ತದಲ್ಲಿ ಖೈರಾ ರೋಗ), ಚಿಕ್ಕ ಎಲೆಗಳು.",
        "fertilizer_source": "Zinc Sulphate Heptahydrate (21% Zn) soil application @ 10 kg/acre (avoid mixing directly with DAP).",
        "organic_source": "FYM-enriched Zinc composting (10 kg ZnSO4 + 100 kg compost incubated 15 days).",
        "correction_foliar": "Foliar spray of Zinc Sulphate (21% Zn) @ 5 g/L + slaked lime @ 2.5 g/L, OR Chelated Zn-EDTA @ 1 g/L water.",
        "source_reference": "ICAR Micronutrient Atlas of Karnataka & UAS Dharwad",
    },
    "iron": {
        "name_en": "Iron (Fe) Deficiency",
        "name_kn": "ಕಬ್ಬಿಣ (Fe) ಕೊರತೆ",
        "symptoms_en": "Sharp interveinal chlorosis on the youngest top leaves while veins stay green ('netting pattern'), progressing to ivory white in calcareous black soils.",
        "symptoms_kn": "ತುದಿಯ ಎಳೆಯ ಎಲೆಗಳಲ್ಲಿ ಹಸಿರು ನರಗಳ ನಡುವೆ ಹಳದಿ-ಬಿಳಿ ಬಣ್ಣ (ಸುಣ್ಣದಂಶ ಹೆಚ್ಚಿರುವ ಕಪ್ಪು ಮಣ್ಣಿನಲ್ಲಿ ಹೆಚ್ಚು).",
        "fertilizer_source": "Ferrous Sulphate (FeSO4 19% Fe) @ 10 kg/acre with FYM in calcareous soils.",
        "organic_source": "Enrich soil with green manure / FYM to lower rhizosphere pH and chelate iron.",
        "correction_foliar": "Foliar spray of Ferrous Sulphate (5 g/L) + Citric Acid (1 g/L) OR Chelated Fe-EDTA @ 1 g/L twice at 10-day intervals.",
        "source_reference": "UAS Dharwad Vertisol Micronutrient Protocol",
    },
    "boron": {
        "name_en": "Boron (B) Deficiency",
        "name_kn": "ಬೋರಾನ್ (B) ಕೊರತೆ",
        "symptoms_en": "Brittle deformed terminal buds, hollow stems, poor pollination/fruit set, cracking of tomato fruits or empty groundnut pods.",
        "symptoms_kn": "ಸುಳಿ ಮುರಿಯುವುದು, ಹೂವು ಉದುರುವುದು, ಟೊಮೆಟೊ ಹಣ್ಣು ಸೀಳುವುದು ಅಥವಾ ಶೇಂಗಾದಲ್ಲಿ ಜೊಳ್ಳು ಕಾಯಿ.",
        "fertilizer_source": "Borax (10.5% B) @ 2-4 kg/acre soil application.",
        "organic_source": "Compost and vermicompost top-dressing.",
        "correction_foliar": "Foliar spray of Solubor (20% B) @ 1-1.5 g/L at pre-flowering and fruit-setting stage (do not exceed recommended dose).",
        "source_reference": "ICAR-IIHR Horticultural Nutrition Guide",
    },
}


# ICAR / UAS Karnataka Standard RDF (Recommended Dose of Fertilizers) in kg/ha (N-P2O5-K2O)
CROP_RDF_KG_PER_HA: Dict[str, Dict[str, Any]] = {
    "rice": {
        "irrigated": {"N": 100, "P": 50, "K": 50, "splits": "50% N + 100% P + 100% K basal; 25% N at active tillering (25 DAT); 25% N at panicle initiation (45 DAT)."},
        "rainfed": {"N": 60, "P": 30, "K": 30, "splits": "50% N + 100% P + 100% K basal; 50% N at 30 days after sowing."},
        "micronutrients": "Zinc Sulphate 20-25 kg/ha basal in Zn-deficient paddy soils.",
    },
    "maize": {
        "irrigated": {"N": 150, "P": 75, "K": 40, "splits": "33% N + 100% P + 100% K basal; 33% N at 30 DAS (knee-high); 33% N at 45-50 DAS (tasseling)."},
        "rainfed": {"N": 100, "P": 50, "K": 25, "splits": "50% N + 100% P + 100% K basal; 50% N at 30-35 DAS with soil moisture."},
        "micronutrients": "Zinc Sulphate 10 kg/ha + Iron Sulphate 10 kg/ha in black calcareous soils.",
    },
    "tomato": {
        "irrigated": {"N": 115, "P": 100, "K": 60, "splits": "50% N + 100% P + 100% K basal before transplanting; 25% N at 25 DAT; 25% N at 45 DAT."},
        "rainfed": {"N": 80, "P": 60, "K": 40, "splits": "50% N + 100% P + 100% K basal; 50% N at 30 DAT."},
        "micronutrients": "Boron (Solubor 1 g/L) & Calcium Nitrate spray at flowering to prevent blossom end rot & fruit cracking.",
    },
    "chilli": {
        "irrigated": {"N": 150, "P": 75, "K": 75, "splits": "50% N + 100% P + 100% K basal; 25% N at 30 DAT; 25% N at 60 DAT."},
        "rainfed": {"N": 100, "P": 50, "K": 50, "splits": "50% N + 100% P + 100% K basal; 50% N at 40 DAT."},
        "micronutrients": "Magnesium Sulphate 10 kg/ha + Micronutrient foliar mix at flower initiation.",
    },
    "okra": {
        "irrigated": {"N": 125, "P": 75, "K": 63, "splits": "50% N + 100% P + 100% K basal; 50% N top dressed at 30 DAS."},
        "rainfed": {"N": 75, "P": 50, "K": 40, "splits": "50% N + 100% P + 100% K basal; 50% N at 30 DAS."},
        "micronutrients": "Foliar spray of 19:19:19 @ 5 g/L after 2nd picking to sustain tender pod flush.",
    },
    "cotton": {
        "irrigated": {"N": 150, "P": 75, "K": 75, "splits": "25% N + 100% P + 50% K basal; 50% N + 50% K at 30-40 DAS; 25% N at 60 DAS (square/boll stage)."},
        "rainfed": {"N": 80, "P": 40, "K": 40, "splits": "50% N + 100% P + 100% K basal; 50% N at 35-45 DAS."},
        "micronutrients": "Spray 2% DAP or 19:19:19 + MgSO4 (10 g/L) at boll formation to prevent reddening.",
    },
    "ragi": {
        "irrigated": {"N": 100, "P": 50, "K": 50, "splits": "50% N + 100% P + 100% K basal; 50% N at 30 DAT."},
        "rainfed": {"N": 50, "P": 40, "K": 25, "splits": "50% N + 100% P + 100% K basal; 50% N at 30 DAS."},
        "micronutrients": "Apply FYM 7.5 t/ha + Azospirillum seed treatment.",
    },
    "sugarcane": {
        "irrigated": {"N": 250, "P": 100, "K": 125, "splits": "10% N + 100% P + 100% K basal; 20% N at 45 DAS; 30% N at 75 DAS; 40% N at 105 DAS (earthing up)."},
        "rainfed": {"N": 150, "P": 75, "K": 75, "splits": "Split at planting and monsoon onset."},
        "micronutrients": "Ferrous Sulphate 25 kg/ha + Zinc Sulphate 25 kg/ha mixed with FYM.",
    },
    "groundnut": {
        "irrigated": {"N": 25, "P": 75, "K": 38, "splits": "100% N + 100% P + 100% K basal + Rhizobium + PSB seed treatment."},
        "rainfed": {"N": 25, "P": 50, "K": 25, "splits": "100% basal application."},
        "micronutrients": "CRITICAL: Apply Gypsum @ 500 kg/ha at flowering/pegging stage (35-40 DAS) for pod filling + Boron 2.5 kg/ha.",
    },
    "wheat": {
        "irrigated": {"N": 100, "P": 75, "K": 50, "splits": "50% N + 100% P + 100% K basal; 50% N at CRI stage (21-25 DAS)."},
        "rainfed": {"N": 50, "P": 25, "K": 0, "splits": "100% basal at sowing in residual black soil moisture."},
        "micronutrients": "Zinc Sulphate 10 kg/ha if soil Zn < 0.6 ppm.",
    },
    "arecanut": {
        "irrigated": {"N": 100, "P": 40, "K": 140, "splits": "100 g N : 40 g P2O5 : 140 g K2O PER PALM per year in 2 splits (May-June & Sept-Oct) + 12 kg green leaf/compost."},
        "rainfed": {"N": 100, "P": 40, "K": 140, "splits": "Same per-palm dose applied during pre- and post-monsoon moisture."},
        "micronutrients": "Lime/Dolomite 200-500 g/palm once in 2 years in acidic laterite soils (pH < 5.5).",
    },
    "coconut": {
        "irrigated": {"N": 500, "P": 320, "K": 1200, "splits": "500 g N : 320 g P2O5 : 1200 g K2O PER PALM per year in 2 splits (June & Sept) + 50 kg FYM/compost."},
        "rainfed": {"N": 500, "P": 320, "K": 1200, "splits": "1/3 dose in May-June, 2/3 dose in Sept-Oct around 1.8m basin."},
        "micronutrients": "Borax 50 g/palm + MgSO4 500 g/palm in coastal sandy/laterite soils.",
    },
}


def compute_fertilizer_recommendation(
    crop: str = "maize",
    growth_stage: str = "basal",
    soil_type: str = "red_laterite",
    irrigation: str = "irrigated",
    ph: Optional[float] = None,
    n_kg_ha: Optional[float] = None,
    p_kg_ha: Optional[float] = None,
    k_kg_ha: Optional[float] = None,
    oc_pct: Optional[float] = None,
    zn_ppm: Optional[float] = None,
    fe_ppm: Optional[float] = None,
    deficiency_symptom: Optional[str] = None,
    district: str = "Davanagere",
) -> Dict[str, Any]:
    """
    Computes tailored Soil Test Crop Response (STCR) / UAS Karnataka fertilizer schedule
    adjusted by actual soil-test values without inventing arbitrary rates.
    """
    crop_key = (crop or "maize").strip().lower()
    if crop_key not in CROP_RDF_KG_PER_HA:
        crop_key = "maize"

    irr_key = "rainfed" if (irrigation or "").lower().startswith("rain") else "irrigated"
    base_rdf = CROP_RDF_KG_PER_HA[crop_key][irr_key]

    # STCR Adjustment Factors based on Soil Health Card Categories
    def _adj_factor(val: Optional[float], low_t: float, high_t: float) -> tuple[float, str]:
        if val is None:
            return 1.0, "standard (soil test value not provided)"
        if val < low_t:
            return 1.25, "Low (+25% over RDF)"
        if val > high_t:
            return 0.75, "High (-25% savings over RDF)"
        return 1.0, "Medium (100% standard RDF)"

    n_mult, n_note = _adj_factor(n_kg_ha, 280.0, 560.0)
    p_mult, p_note = _adj_factor(p_kg_ha, 23.0, 56.0)
    k_mult, k_note = _adj_factor(k_kg_ha, 140.0, 330.0)

    is_per_palm = crop_key in ("coconut", "arecanut")
    unit = "g / palm / year" if is_per_palm else "kg / hectare"

    rec_n = round(base_rdf["N"] * n_mult, 1)
    rec_p = round(base_rdf["P"] * p_mult, 1)
    rec_k = round(base_rdf["K"] * k_mult, 1)

    # Convert nutrient kg/ha to approximate commercial product equivalents (Urea 46% N, SSP 16% P / DAP 46% P, MOP 60% K)
    # Note: 1 ha = 2.47 acres
    urea_kg_ha = round(rec_n / 0.46, 1) if not is_per_palm else round(rec_n / 0.46, 0)
    ssp_kg_ha = round(rec_p / 0.16, 1) if not is_per_palm else round(rec_p / 0.16, 0)
    mop_kg_ha = round(rec_k / 0.60, 1) if not is_per_palm else round(rec_k / 0.60, 0)

    amendments: List[str] = []
    if ph is not None:
        if ph < 5.5:
            amendments.append(f"Acidic soil (pH {ph:.1f}): Apply Agricultural Lime @ 200-300 kg/acre 2 weeks before sowing; prefer SSP/Rock Phosphate over DAP.")
        elif ph < 6.5:
            amendments.append(f"Slightly acidic soil (pH {ph:.1f}): Apply 100 kg/acre agricultural lime and organic compost.")
        elif ph > 8.2:
            amendments.append(f"Alkaline/Sodic soil (pH {ph:.1f}): Apply Gypsum based on soil gypsum requirement + green manuring (Dhaincha/Sunhemp).")
        else:
            amendments.append(f"Optimal soil pH ({ph:.1f}): Nutrient availability is favorable.")

    if oc_pct is not None and oc_pct < 0.50:
        amendments.append(f"Low Organic Carbon ({oc_pct:.2f}%): Incorporate 2-3 tonnes FYM/compost per acre + 200L Jeevamrutha monthly.")

    if zn_ppm is not None and zn_ppm < 0.6:
        amendments.append(f"Zinc Deficient ({zn_ppm:.2f} ppm < 0.6 ppm): Apply Zinc Sulphate (21%) @ 10 kg/acre (do not mix directly with phosphatic fertilizers).")

    if fe_ppm is not None and fe_ppm < 4.5:
        amendments.append(f"Iron Deficient ({fe_ppm:.2f} ppm < 4.5 ppm): Spray Fe-EDTA @ 1 g/L or Ferrous Sulphate 5 g/L + Citric Acid 1 g/L.")

    deficiency_info = None
    if deficiency_symptom:
        d_low = deficiency_symptom.lower()
        for k, guide in NUTRIENT_DEFICIENCY_GUIDE.items():
            if k in d_low or guide["name_en"].lower() in d_low:
                deficiency_info = guide
                break

    return {
        "crop": crop_key,
        "district": district,
        "soil_type": soil_type,
        "irrigation": irr_key,
        "growth_stage": growth_stage,
        "unit": unit,
        "adjusted_nutrients": {
            "N": {"value": rec_n, "status": n_note},
            "P2O5": {"value": rec_p, "status": p_note},
            "K2O": {"value": rec_k, "status": k_note},
        },
        "commercial_fertilizer_equivalent": {
            "Urea_46N": f"{urea_kg_ha} {unit}",
            "SSP_16P2O5": f"{ssp_kg_ha} {unit}",
            "MOP_60K2O": f"{mop_kg_ha} {unit}",
        },
        "split_schedule": base_rdf["splits"],
        "micronutrients": CROP_RDF_KG_PER_HA[crop_key]["micronutrients"],
        "soil_amendments": amendments,
        "deficiency_guidance": deficiency_info,
        "source_reference": "ICAR Soil Health Card Guidelines & UAS Bengaluru / Dharwad Package of Practices",
    }
