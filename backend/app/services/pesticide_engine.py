"""
Phase 9: Verified Pesticide Recommendation & Safety Validation Engine.
Enforces CIBRC (Central Insecticides Board and Registration Committee) & ICAR / UAS
label compliance. Blocks unverified pesticides, invented doses, or off-label crop uses.
Always prioritizes Integrated Pest Management (IPM) & non-chemical controls first.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# Verified CIBRC / ICAR / UAS Karnataka Pesticide Registry
CIBRC_VERIFIED_REGISTRY: Dict[str, Dict[str, Any]] = {
    "mancozeb_75_wp": {
        "active_ingredient": "Mancozeb 75% WP",
        "trade_examples": "Dithane M-45 / Indofil M-45",
        "cibrc_registered": True,
        "category": "Fungicide (Contact)",
        "permitted_crops": ["tomato", "potato", "chilli", "okra", "onion", "groundnut", "maize", "rice"],
        "target_conditions": [
            "tomato_early_blight", "tomato_late_blight", "potato_early_blight",
            "potato_late_blight", "chilli_anthracnose", "onion_purple_blotch",
            "maize_northern_leaf_blight", "groundnut_tikka_spot",
        ],
        "dose_value": 2.5,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre (500 L/ha)",
        "application_method": "Foliar spray ensuring thorough coverage on upper & lower leaf surfaces.",
        "phi_days": 7,
        "re_entry_hours": 24,
        "ppe": "Nitrile gloves, protective mask/respirator, goggles, full-sleeve clothing.",
        "environmental_precautions": "Toxic to aquatic organisms; avoid spraying near ponds, lakes, or irrigation channels.",
        "source_reference": "CIBRC Approved Major Uses of Fungicides & UAS Bengaluru Package of Practices",
    },
    "azoxystrobin_difenoconazole": {
        "active_ingredient": "Azoxystrobin 18.2% + Difenoconazole 11.4% SC",
        "trade_examples": "Amistar Top",
        "cibrc_registered": True,
        "category": "Fungicide (Systemic + Translaminar)",
        "permitted_crops": ["tomato", "chilli", "rice", "maize", "onion", "cotton"],
        "target_conditions": [
            "tomato_early_blight", "tomato_late_blight", "chilli_anthracnose",
            "rice_sheath_blight", "rice_blast", "onion_purple_blotch", "maize_common_rust",
        ],
        "dose_value": 1.0,
        "dose_unit": "ml/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Foliar spray at early disease onset; repeat after 10-14 days only if required.",
        "phi_days": 5,
        "re_entry_hours": 12,
        "ppe": "Gloves, face mask, long sleeves.",
        "environmental_precautions": "Do not contaminate waterways; rotate FRAC groups to prevent resistance.",
        "source_reference": "CIBRC Label Claim & ICAR-IIHR Vegetable Pathology Advisory",
    },
    "copper_oxychloride_50_wp": {
        "active_ingredient": "Copper Oxychloride 50% WP",
        "trade_examples": "Blitox-50 / Blue Copper",
        "cibrc_registered": True,
        "category": "Bactericide / Fungicide",
        "permitted_crops": ["tomato", "chilli", "potato", "cotton", "arecanut", "coconut", "rice"],
        "target_conditions": [
            "tomato_bacterial_spot", "chilli_bacterial_spot", "cotton_bacterial_blight",
            "arecanut_koleroga", "coconut_bud_rot", "tomato_late_blight",
        ],
        "dose_value": 3.0,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre (crown drench 500 ml/palm for coconut/arecanut)",
        "application_method": "Foliar spray for field crops; crown drenching / bunch spraying (1% Bordeaux alternative) for palms.",
        "phi_days": 7,
        "re_entry_hours": 24,
        "ppe": "Gloves, eye protection, respiratory mask.",
        "environmental_precautions": "Avoid mixing with acidic sprays or spraying during extreme midday heat.",
        "source_reference": "CIBRC Fungicide Label & CPCRI Kasaragod / UAS Shivamogga Advisory",
    },
    "tricyclazole_75_wp": {
        "active_ingredient": "Tricyclazole 75% WP",
        "trade_examples": "Beam / Baan",
        "cibrc_registered": True,
        "category": "Fungicide (Systemic)",
        "permitted_crops": ["rice", "ragi"],
        "target_conditions": ["rice_blast", "ragi_blast"],
        "dose_value": 0.6,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Preventive/curative foliar spray at tillering and panicle initiation / neck emergence.",
        "phi_days": 30,
        "re_entry_hours": 24,
        "ppe": "Mask, gloves, protective apron.",
        "environmental_precautions": "Strictly observe 30-day Pre-Harvest Interval before paddy harvesting.",
        "source_reference": "CIBRC Approved Uses & ICAR-IIRR Paddy Blast Advisory",
    },
    "streptocycline_coc": {
        "active_ingredient": "Streptomycin Sulphate 90% + Tetracycline Hydrochloride 10% (or Validamycin / COC alternative)",
        "trade_examples": "Bactrinashak / Plantomycin (note: antibiotic restrictions apply per CIBRC Gazette)",
        "cibrc_registered": True,
        "category": "Bactericide (Restricted / KVK-guided)",
        "permitted_crops": ["rice", "cotton", "tomato"],
        "target_conditions": ["rice_bacterial_blight", "cotton_bacterial_blight", "tomato_bacterial_spot"],
        "dose_value": 0.1,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Consult local KVK before antibiotic use; prefer Copper Oxychloride @ 3 g/L + Pseudomonas fluorescens first.",
        "phi_days": 15,
        "re_entry_hours": 24,
        "ppe": "Gloves, mask.",
        "environmental_precautions": "Follow CIBRC antibiotic stewardship guidelines; avoid indiscriminate routine sprays.",
        "source_reference": "ICAR Bacterial Blight Stewardship & UAS Raichur POP",
    },
    "emamectin_benzoate_5_sg": {
        "active_ingredient": "Emamectin Benzoate 5% SG",
        "trade_examples": "Proclaim / EM-1",
        "cibrc_registered": True,
        "category": "Insecticide (Avermectin)",
        "permitted_crops": ["maize", "cotton", "okra", "chilli", "tomato", "brinjal"],
        "target_conditions": [
            "fall_armyworm", "maize_fall_armyworm", "fruit_borer", "okra_fruit_borer",
            "pink_bollworm", "cotton_bollworm", "brinjal_shoot_borer",
        ],
        "dose_value": 0.4,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Direct spray into leaf whorls (for maize FAW) or onto fruiting shoots during evening hours.",
        "phi_days": 3,
        "re_entry_hours": 12,
        "ppe": "Gloves, mask, full-sleeve shirt.",
        "environmental_precautions": "Toxic to bees during active foraging; spray in late afternoon after bee activity ceases.",
        "source_reference": "CIBRC CIB&RC Label Claim & ICAR-IIMR Fall Armyworm Advisory",
    },
    "chlorantraniliprole_18_5_sc": {
        "active_ingredient": "Chlorantraniliprole 18.5% SC",
        "trade_examples": "Coragen",
        "cibrc_registered": True,
        "category": "Insecticide (Diamide)",
        "permitted_crops": ["rice", "cotton", "tomato", "okra", "brinjal", "sugarcane", "maize", "chilli"],
        "target_conditions": [
            "stem_borer", "pink_bollworm", "cotton_bollworm", "fruit_borer",
            "okra_fruit_borer", "fall_armyworm", "maize_fall_armyworm",
        ],
        "dose_value": 0.3,
        "dose_unit": "ml/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Foliar spray at ETL (Economic Threshold Level) on leaves/shoots.",
        "phi_days": 3,
        "re_entry_hours": 12,
        "ppe": "Gloves, mask.",
        "environmental_precautions": "Do not apply consecutive sprays across generations to prevent diamide resistance.",
        "source_reference": "CIBRC Major Uses of Insecticides & UAS Dharwad IPM Manual",
    },
    "thiamethoxam_25_wg": {
        "active_ingredient": "Thiamethoxam 25% WG",
        "trade_examples": "Actara",
        "cibrc_registered": True,
        "category": "Insecticide (Neonicotinoid — Sucking Pests)",
        "permitted_crops": ["tomato", "chilli", "okra", "cotton", "rice", "wheat", "brinjal"],
        "target_conditions": [
            "whitefly", "tomato_leaf_curl", "chilli_leaf_curl",
            "okra_yellow_vein_mosaic", "aphids", "thrips", "brown_planthopper",
        ],
        "dose_value": 0.3,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Spray focusing on leaf undersides where whiteflies, aphids, and jassids feed.",
        "phi_days": 5,
        "re_entry_hours": 12,
        "ppe": "Gloves, mask, eye protection.",
        "environmental_precautions": "HIGH BEE TOXICITY: Never spray during active flowering / pollination hours.",
        "source_reference": "CIBRC Registered Label & ICAR-NCIPM Vector Management Protocol",
    },
    "wettable_sulphur_80_wp": {
        "active_ingredient": "Sulphur 80% WDG / WP",
        "trade_examples": "Sulfex / Thiovit",
        "cibrc_registered": True,
        "category": "Fungicide / Acaricide (Powdery Mildew & Mites)",
        "permitted_crops": ["okra", "chilli", "tomato", "groundnut", "wheat", "cotton"],
        "target_conditions": ["powdery_mildew", "mites", "chilli_mites"],
        "dose_value": 2.5,
        "dose_unit": "g/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Uniform foliar spray during cool morning/evening hours.",
        "phi_days": 5,
        "re_entry_hours": 12,
        "ppe": "Goggles, mask, gloves.",
        "environmental_precautions": "Do not spray when ambient temperature exceeds 35°C (risk of leaf scorching).",
        "source_reference": "CIBRC Fungicide Guidelines",
    },
    "propiconazole_25_ec": {
        "active_ingredient": "Propiconazole 25% EC",
        "trade_examples": "Tilt",
        "cibrc_registered": True,
        "category": "Fungicide (Triazole)",
        "permitted_crops": ["wheat", "maize", "rice", "groundnut"],
        "target_conditions": ["wheat_leaf_rust", "wheat_stripe_rust", "maize_common_rust", "rice_brown_spot"],
        "dose_value": 1.0,
        "dose_unit": "ml/L",
        "water_volume_l_per_acre": "200 L/acre",
        "application_method": "Foliar spray at initial rust pustule appearance.",
        "phi_days": 30,
        "re_entry_hours": 24,
        "ppe": "Gloves, mask, protective clothing.",
        "environmental_precautions": "Avoid runoff into fish-bearing paddy waters.",
        "source_reference": "CIBRC Approved Uses & ICAR-IIWBR Wheat Rust Advisory",
    },
}


# Organic & IPM Controls (Always prioritized first)
IPM_FIRST_CONTROLS: Dict[str, Dict[str, Any]] = {
    "fungal": {
        "cultural": "Remove & burn/bury infected lower leaves; maintain proper plant spacing and field drainage to reduce humidity.",
        "biological": "Soil/seed application of Trichoderma viride (4-10 g/kg seed or 2 kg/acre mixed with 50 kg FYM) or Pseudomonas fluorescens (10 g/L foliar spray).",
        "botanical": "Spray Neem Oil (Azadirachtin 1500/10000 ppm) @ 2-3 ml/L as preventive barrier.",
    },
    "viral_vector": {
        "cultural": "Uproot and destroy early virus-infected plants immediately; grow 2-3 border rows of Maize/Sorghum as barrier crop.",
        "mechanical": "Install 10-15 Yellow Sticky Traps/acre for whiteflies & aphids, and Blue Sticky Traps for thrips.",
        "botanical": "Spray Neem Seed Kernel Extract (NSKE 5%) or Azadirachtin 10,000 ppm @ 2-3 ml/L targeting leaf undersides.",
    },
    "chewing_pest": {
        "cultural": "Deep summer ploughing to expose pupae; border trap crop (Marigold 1:16 rows for Helicoverpa).",
        "mechanical": "Install 5-8 species-specific Pheromone Traps/acre; handpick early egg masses and larvae.",
        "biological": "Release Trichogramma egg parasitoids (40,000-60,000/acre) or spray Beauveria bassiana / Metarhizium / HaNPV (250 LE/ha) / Bt formulations.",
    },
    "beneficial": {
        "cultural": "CONSERVATION ONLY: Do NOT apply insecticides. Maintain flowering border strips (marigold/coriander) to sustain beneficial predators & pollinators.",
        "mechanical": "No mechanical trapping needed.",
        "biological": "Beneficial insect naturally suppresses aphids, thrips, mites, or enhances pollination.",
    },
}


def validate_and_recommend_pesticide(
    crop: str,
    target_condition: str,
    lang: str = "en",
) -> Dict[str, Any]:
    """
    Validates (crop, target_condition) strictly against CIBRC_VERIFIED_REGISTRY.
    Never invents pesticide names, concentrations, or off-label crop recommendations.
    """
    crop_norm = (crop or "").strip().lower()
    cond_norm = (target_condition or "").strip().lower()

    # Handle healthy / beneficial states safely
    if "healthy" in cond_norm or "mature" in cond_norm:
        return {
            "status": "no_spray_needed",
            "verified": True,
            "crop": crop_norm,
            "target_condition": cond_norm,
            "ipm_priority": {
                "cultural": "Crop appears healthy. Continue routine field scouting twice weekly and balanced irrigation.",
                "biological": "Optional preventive foliar spray of Neem Oil 10,000 ppm @ 2 ml/L only if neighbouring plots show pest activity.",
            },
            "verified_chemicals": [],
            "safety_notice": "No chemical fungicide or insecticide is required for healthy plants. Avoid unnecessary sprays.",
            "expert_consultation_required": False,
        }

    if "beneficial" in cond_norm:
        return {
            "status": "beneficial_organism_protect",
            "verified": True,
            "crop": crop_norm,
            "target_condition": cond_norm,
            "ipm_priority": IPM_FIRST_CONTROLS["beneficial"],
            "verified_chemicals": [],
            "safety_notice": "DO NOT SPRAY PESTICIDES. This is a beneficial insect that helps pollinate crops or eat harmful pests.",
            "expert_consultation_required": False,
        }

    # Search verified registry for strict (crop, target_condition) match
    matched_chemicals: List[Dict[str, Any]] = []
    for chem_id, spec in CIBRC_VERIFIED_REGISTRY.items():
        if not spec.get("cibrc_registered"):
            continue
        crop_ok = crop_norm in spec["permitted_crops"]
        cond_ok = (cond_norm in spec["target_conditions"]) or any(
            t in cond_norm or cond_norm in t for t in spec["target_conditions"]
        )
        if crop_ok and cond_ok:
            matched_chemicals.append({
                "registry_id": chem_id,
                "active_ingredient": spec["active_ingredient"],
                "category": spec["category"],
                "cibrc_registered": True,
                "permitted_crop_verified": crop_norm,
                "dose": f"{spec['dose_value']} {spec['dose_unit']}",
                "water_volume": spec["water_volume_l_per_acre"],
                "application_method": spec["application_method"],
                "phi_days": spec["phi_days"],
                "re_entry_hours": spec["re_entry_hours"],
                "ppe": spec["ppe"],
                "environmental_precautions": spec["environmental_precautions"],
                "source_reference": spec["source_reference"],
            })

    # Determine IPM group
    if any(k in cond_norm for k in ["curl", "mosaic", "whitefly", "aphid", "thrips", "yvmv"]):
        ipm = IPM_FIRST_CONTROLS["viral_vector"]
    elif any(k in cond_norm for k in ["worm", "borer", "beetle", "armyworm", "pest"]):
        ipm = IPM_FIRST_CONTROLS["chewing_pest"]
    else:
        ipm = IPM_FIRST_CONTROLS["fungal"]

    if not matched_chemicals:
        return {
            "status": "expert_confirmation_required",
            "verified": False,
            "crop": crop_norm,
            "target_condition": cond_norm,
            "ipm_priority": ipm,
            "verified_chemicals": [],
            "safety_notice": (
                f"No verified CIBRC label entry found for crop='{crop_norm}' and target='{cond_norm}'. "
                "Do not apply unverified chemicals. Please consult your nearest Krishi Vigyan Kendra (KVK) "
                "or Karnataka State Agriculture Officer (Raitha Samparka Kendra) with the plant sample."
            ),
            "expert_consultation_required": True,
        }

    return {
        "status": "verified_recommendation",
        "verified": True,
        "crop": crop_norm,
        "target_condition": cond_norm,
        "ipm_priority": ipm,
        "verified_chemicals": matched_chemicals,
        "safety_notice": (
            f"Follow CIBRC label dosage strictly. Pre-Harvest Interval (PHI): {matched_chemicals[0]['phi_days']} days. "
            f"Wear PPE: {matched_chemicals[0]['ppe']}"
        ),
        "expert_consultation_required": False,
    }
