"""
Phase 8: Real Soil-Test Report Parser (PDF, Text, CSV, Image OCR-check).
Extracts Soil Health Card measurements (pH, EC, OC, N, P, K, Zn, Fe, S, B)
using PyMuPDF (fitz) and structured regex extraction.
Never fabricates lab measurements when a PDF or image has no extractable numbers.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False


def extract_text_from_document(file_bytes: bytes, filename: str = "report.pdf") -> Dict[str, Any]:
    """Extracts raw text from PDF, TXT, CSV, or JSON soil reports."""
    fn = (filename or "").lower()
    if fn.endswith(".pdf"):
        if not PYMUPDF_AVAILABLE:
            return {"status": "error", "text": "", "reason": "PyMuPDF (fitz) unavailable for PDF parsing."}
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            pages_text = [page.get_text("text") for page in doc]
            full_text = "\n".join(pages_text).strip()
            return {"status": "ok", "text": full_text, "page_count": len(doc), "source_type": "pdf"}
        except Exception as exc:
            logger.warning("PDF parse error for %s: %s", filename, exc)
            return {"status": "error", "text": "", "reason": str(exc), "source_type": "pdf"}

    if any(fn.endswith(ext) for ext in (".txt", ".csv", ".json", ".md")):
        try:
            txt = file_bytes.decode("utf-8", errors="replace").strip()
            return {"status": "ok", "text": txt, "page_count": 1, "source_type": "text"}
        except Exception as exc:
            return {"status": "error", "text": "", "reason": str(exc), "source_type": "text"}

    return {
        "status": "unsupported_binary",
        "text": "",
        "source_type": "image_or_binary",
        "reason": "Scanned image or binary upload requires visual/OCR inspection or manual value confirmation.",
    }


def parse_soil_metrics_from_text(raw_text: str) -> Dict[str, Optional[float]]:
    """Parses Soil Health Card numeric parameters from extracted text."""
    text = " ".join((raw_text or "").replace(",", " ").split())
    metrics: Dict[str, Optional[float]] = {
        "ph": None, "ec": None, "oc": None,
        "n": None, "p": None, "k": None,
        "zn": None, "fe": None, "s": None, "b": None,
    }
    if not text:
        return metrics

    patterns = {
        "ph": [r"\bpH\b\s*[:=\-]?\s*(\d{1,2}(?:\.\d{1,2})?)"],
        "ec": [r"\b(?:EC|Electrical\s*Conductivity)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,3})?)"],
        "oc": [r"\b(?:OC|Organic\s*Carbon)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,3})?)"],
        "n": [r"\b(?:Available\s*)?(?:Nitrogen|N)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "p": [r"\b(?:Available\s*)?(?:Phosphorus|P2O5|P)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "k": [r"\b(?:Available\s*)?(?:Potassium|Potash|K2O|K)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "zn": [r"\b(?:Zinc|Zn)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "fe": [r"\b(?:Iron|Fe)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "s": [r"\b(?:Sulphur|Sulfur|S)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
        "b": [r"\b(?:Boron|B)\b\s*(?:\([^)]*\))?\s*[:=\-]?\s*(\d+(?:\.\d{1,2})?)"],
    }

    bounds = {
        "ph": (3.0, 10.5),
        "ec": (0.01, 20.0),
        "oc": (0.01, 5.0),
        "n": (10.0, 2000.0),
        "p": (1.0, 500.0),
        "k": (5.0, 2000.0),
        "zn": (0.05, 50.0),
        "fe": (0.1, 200.0),
        "s": (0.5, 200.0),
        "b": (0.05, 20.0),
    }

    for key, pat_list in patterns.items():
        for pat in pat_list:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                try:
                    val = float(m.group(1))
                    lo, hi = bounds[key]
                    if lo <= val <= hi:
                        metrics[key] = val
                        break
                except ValueError:
                    pass
    return metrics


def interpret_soil_report(
    file_bytes: Optional[bytes] = None,
    filename: str = "soil_report.pdf",
    manual_values: Optional[Dict[str, Optional[float]]] = None,
    district: str = "Davanagere",
    crop: str = "maize",
    lang: str = "kn",
) -> Dict[str, Any]:
    """
    Full Soil-Test Report interpreter: extracts measurements if a document is supplied,
    combines with any manual values, classifies fertility status, and delegates fertilizer
    calculations to the verified fertilizer engine.
    """
    from backend.app.services.fertilizer_engine import compute_fertilizer_recommendation

    extracted_text = ""
    source_type = "manual"
    parsed_metrics: Dict[str, Optional[float]] = {k: None for k in ["ph", "ec", "oc", "n", "p", "k", "zn", "fe", "s", "b"]}

    if file_bytes:
        doc_res = extract_text_from_document(file_bytes, filename=filename)
        extracted_text = doc_res.get("text", "")
        source_type = doc_res.get("source_type", "pdf")
        if extracted_text:
            parsed_metrics = parse_soil_metrics_from_text(extracted_text)

    if manual_values:
        for k, v in manual_values.items():
            if v is not None and k in parsed_metrics:
                parsed_metrics[k] = float(v)

    found_count = sum(1 for v in parsed_metrics.values() if v is not None)
    if found_count == 0:
        msg_kn = (
            f"📎 ಸ್ವೀಕರಿಸಿದ ದಾಖಲೆ `{filename}` ನಿಂದ ನಿಖರವಾದ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಸಂಖ್ಯೆಗಳು (pH, N, P, K, OC) ಓದಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ "
            "(ಇದು ಸ್ಕ್ಯಾನ್ ಮಾಡಿದ ಚಿತ್ರ ಅಥವಾ ಹಸ್ತಪ್ರತಿ ವರದಿಯಾಗಿರಬಹುದು).\n"
            "• ಊಹಾಪೋಹದ ಅಂಕಿಅಂಶಗಳನ್ನು ನೀಡುವುದು ಸುರಕ್ಷಿತವಲ್ಲ.\n"
            "• ದಯವಿಟ್ಟು ಮಣ್ಣು ಪರೀಕ್ಷೆ ಕಾರ್ಡ್ (🧪) ಫಾರ್ಮ್‌ನಲ್ಲಿ ನಿಮ್ಮ pH, N, P, K ಮತ್ತು OC ಮೌಲ್ಯಗಳನ್ನು ನಮೂದಿಸಿ."
        )
        msg_en = (
            f"📎 Could not extract numeric lab measurements (pH, N, P, K, OC) from `{filename}` "
            "(the file may be a scanned image or handwritten report without embedded text).\n"
            "• Raithanna will never fabricate lab soil measurements.\n"
            "• Please enter your Soil Health Card numbers using the 🧪 Soil Report form for verified fertilizer calculations."
        )
        return {
            "status": "no_measurements_extracted",
            "filename": filename,
            "source_type": source_type,
            "metrics": parsed_metrics,
            "reply": msg_kn if lang == "kn" else msg_en,
            "response_kn": msg_kn,
            "response_en": msg_en,
        }

    # Build ratings per ICAR Soil Health Card norms
    ph = parsed_metrics["ph"]
    ec = parsed_metrics["ec"]
    oc = parsed_metrics["oc"]
    n_val = parsed_metrics["n"]
    p_val = parsed_metrics["p"]
    k_val = parsed_metrics["k"]
    zn_val = parsed_metrics["zn"]
    fe_val = parsed_metrics["fe"]

    fert_rec = compute_fertilizer_recommendation(
        crop=crop,
        ph=ph,
        n_kg_ha=n_val,
        p_kg_ha=p_val,
        k_kg_ha=k_val,
        oc_pct=oc,
        zn_ppm=zn_val,
        fe_ppm=fe_val,
        district=district,
    )

    def _rate(val: Optional[float], lo: float, hi: float, kn_labels=("ಕಡಿಮೆ (Low)", "ಮಧ್ಯಮ (Medium)", "ಹೆಚ್ಚು (High)")):
        if val is None:
            return "Not reported"
        if val < lo:
            return kn_labels[0]
        if val > hi:
            return kn_labels[2]
        return kn_labels[1]

    lines_en = [f"[Soil-Test Report Interpretation]: {district} District (Source: {filename})", ""]
    lines_kn = [f"[ಮಣ್ಣು ಪರೀಕ್ಷೆ ವರದಿ ವಿಶ್ಲೇಷಣೆ]: {district} ಜಿಲ್ಲೆ (ಮೂಲ: {filename})", ""]

    if ph is not None:
        ph_lbl = "Acidic (ಆಮ್ಲೀಯ)" if ph < 6.5 else ("Alkaline (ಕ್ಷಾರೀಯ)" if ph > 7.8 else "Neutral / Optimal (ತಟಸ್ಥ / ಉತ್ತಮ)")
        lines_en.append(f"• Soil pH: {ph:.2f} — {ph_lbl}")
        lines_kn.append(f"• ಮಣ್ಣಿನ pH: {ph:.2f} — {ph_lbl}")
    if ec is not None:
        ec_lbl = "Normal (ಸಾಮಾನ್ಯ)" if ec < 1.0 else ("Slightly Saline" if ec <= 2.0 else "Saline (ಲವಣಯುಕ್ತ)")
        lines_en.append(f"• Electrical Conductivity (EC): {ec:.2f} dS/m — {ec_lbl}")
        lines_kn.append(f"• ವಿದ್ಯುತ್ ವಾಹಕತೆ (EC): {ec:.2f} dS/m — {ec_lbl}")
    if oc is not None:
        lines_en.append(f"• Organic Carbon (OC): {oc:.2f}% — {_rate(oc, 0.5, 0.75)}")
        lines_kn.append(f"• ಸಾವಯವ ಇಂಗಾಲ (OC): {oc:.2f}% — {_rate(oc, 0.5, 0.75)}")
    if n_val is not None:
        lines_en.append(f"• Available Nitrogen (N): {n_val:.1f} kg/ha — {_rate(n_val, 280, 560)}")
        lines_kn.append(f"• ಸಾರಜನಕ (N): {n_val:.1f} kg/ha — {_rate(n_val, 280, 560)}")
    if p_val is not None:
        lines_en.append(f"• Available Phosphorus (P): {p_val:.1f} kg/ha — {_rate(p_val, 23, 56)}")
        lines_kn.append(f"• ರಂಜಕ (P): {p_val:.1f} kg/ha — {_rate(p_val, 23, 56)}")
    if k_val is not None:
        lines_en.append(f"• Available Potassium (K): {k_val:.1f} kg/ha — {_rate(k_val, 140, 330)}")
        lines_kn.append(f"• ಪೊಟ್ಯಾಷ್ (K): {k_val:.1f} kg/ha — {_rate(k_val, 140, 330)}")
    if zn_val is not None:
        lines_en.append(f"• Zinc (Zn): {zn_val:.2f} ppm — {'Deficient (<0.6)' if zn_val < 0.6 else 'Sufficient'}")
        lines_kn.append(f"• ಸತು (Zinc): {zn_val:.2f} ppm — {'ಕೊರತೆ (<0.6)' if zn_val < 0.6 else 'ಸಾಕಷ್ಟಿದೆ'}")
    if fe_val is not None:
        lines_en.append(f"• Iron (Fe): {fe_val:.2f} ppm — {'Deficient (<4.5)' if fe_val < 4.5 else 'Sufficient'}")
        lines_kn.append(f"• ಕಬ್ಬಿಣ (Iron): {fe_val:.2f} ppm — {'ಕೊರತೆ (<4.5)' if fe_val < 4.5 else 'ಸಾಕಷ್ಟಿದೆ'}")

    lines_en.extend([
        "",
        f"[Soil-Test Adjusted Fertilizer Plan for {fert_rec['crop'].title()} ({fert_rec['irrigation']})]:",
        f"• Nutrient Target: N={fert_rec['adjusted_nutrients']['N']['value']}, P2O5={fert_rec['adjusted_nutrients']['P2O5']['value']}, K2O={fert_rec['adjusted_nutrients']['K2O']['value']} {fert_rec['unit']}",
        f"• Fertilizer Equivalent: Urea {fert_rec['commercial_fertilizer_equivalent']['Urea_46N']} | SSP {fert_rec['commercial_fertilizer_equivalent']['SSP_16P2O5']} | MOP {fert_rec['commercial_fertilizer_equivalent']['MOP_60K2O']}",
        f"• Split Schedule: {fert_rec['split_schedule']}",
    ])
    lines_kn.extend([
        "",
        f"[ಮಣ್ಣು ಪರೀಕ್ಷೆ ಆಧಾರಿತ ಗೊಬ್ಬರ ಶಿಫಾರಸು ({fert_rec['crop'].title()})]:",
        f"• ಅಗತ್ಯ ಪೋಷಕಾಂಶಗಳು: N={fert_rec['adjusted_nutrients']['N']['value']}, P2O5={fert_rec['adjusted_nutrients']['P2O5']['value']}, K2O={fert_rec['adjusted_nutrients']['K2O']['value']} {fert_rec['unit']}",
        f"• ಗೊಬ್ಬರ ಪ್ರಮಾಣ: ಯೂರಿಯಾ {fert_rec['commercial_fertilizer_equivalent']['Urea_46N']} | ಎಸ್.ಎಸ್.ಪಿ {fert_rec['commercial_fertilizer_equivalent']['SSP_16P2O5']} | ಎಂ.ಒ.ಪಿ {fert_rec['commercial_fertilizer_equivalent']['MOP_60K2O']}",
        f"• ವಿಭಜಿತ ಪದ್ಧತಿ: {fert_rec['split_schedule']}",
    ])
    for am in fert_rec["soil_amendments"]:
        lines_en.append(f"• {am}")
        lines_kn.append(f"• {am}")

    lines_en.append(f"\nSource: {fert_rec['source_reference']}")
    lines_kn.append(f"\nಮೂಲ: {fert_rec['source_reference']}")

    res_en = "\n".join(lines_en)
    res_kn = "\n".join(lines_kn)
    return {
        "status": "success",
        "filename": filename,
        "source_type": source_type,
        "metrics": parsed_metrics,
        "fertilizer_plan": fert_rec,
        "reply": res_kn if lang == "kn" else res_en,
        "response_kn": res_kn,
        "response_en": res_en,
        "sources": [fert_rec["source_reference"], "Karnataka Soil Health Card Portal (soilhealth.dac.gov.in)"],
    }
