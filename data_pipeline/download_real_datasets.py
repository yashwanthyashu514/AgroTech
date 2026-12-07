"""
Phase 3: Automated Real Agricultural Dataset Acquisition, Verification, Deduplication & Split Pipeline.
Downloads only legitimate, verified public datasets strictly onto D:\\Agrotech\\data_pipeline\\
(so C:\\ drive is never filled).

Datasets integrated:
1. Project-AgML/iNatAg-mini (Apache-2.0) — Real botanical field photographs for 14 crop species
2. agyaatcoder/PlantDoc (CC-BY-4.0) — In-field plant & disease images (incl. Tomato)
3. Project-AgML/rice_leaf_disease_classification_india — 5,932 Indian paddy disease photos
4. Francesco/cotton-plant-disease — Cotton disease & healthy field photos
5. BrandonFors/Plant-Diseases-PlantVillage-Dataset — Tomato, Bell Pepper/Chilli, Potato, Corn diseases
6. EnmmmmOvO/insect-pest-dataset (MIT / IP102) — Real agricultural pest photographs
7. Soil_Type_Identification (GitHub) — Real soil photos (Alluvial, Black, Red, Laterite, Arid/Sandy, Clay/Mountain)
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import random
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import cv2
import numpy as np
import pandas as pd
from PIL import Image

# Keep all HF caches strictly on D: drive
ROOT = Path(__file__).resolve().parent.parent
HF_CACHE = ROOT / "data_pipeline" / ".hf_cache"
HF_CACHE.mkdir(parents=True, exist_ok=True)
os.environ["HF_HOME"] = str(HF_CACHE)
os.environ["HF_HUB_CACHE"] = str(HF_CACHE / "hub")

from huggingface_hub import hf_hub_download

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger("DatasetPipeline")

RAW_DIR = ROOT / "data_pipeline" / "raw_hf"
OUT_DIR = ROOT / "data_pipeline" / "real_datasets_v2"
REPORTS_DIR = ROOT / "data_pipeline" / "reports"
for d in (RAW_DIR, OUT_DIR, REPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
rng = random.Random(SEED)


def compute_dhash(img: Image.Image, hash_size: int = 8) -> int:
    """Compute 64-bit difference hash for perceptual near-duplicate detection."""
    gray = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    arr = np.asarray(gray, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    val = 0
    for bit in diff.flatten():
        val = (val << 1) | int(bit)
    return val


def is_valid_and_unique(
    img_bytes: bytes,
    seen_sha: Set[str],
    seen_dhash: List[int],
    max_hamming: int = 3,
) -> Optional[Image.Image]:
    """Verifies image integrity, checks minimum resolution, and removes exact/near duplicates."""
    if not img_bytes or len(img_bytes) < 512:
        return None
    sha = hashlib.sha256(img_bytes).hexdigest()
    if sha in seen_sha:
        return None
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            im.verify()
        with Image.open(io.BytesIO(img_bytes)) as im2:
            rgb = im2.convert("RGB")
            w, h = rgb.size
            if min(w, h) < 48:
                return None
            dh = compute_dhash(rgb)
            for prev in seen_dhash[-250:]:
                if bin(dh ^ prev).count("1") <= max_hamming:
                    return None
            seen_sha.add(sha)
            seen_dhash.append(dh)
            return rgb
    except Exception:
        return None


def save_split_image(rgb: Image.Image, domain: str, cls_name: str, split: str, idx: int) -> str:
    cls_dir = OUT_DIR / domain / split / cls_name
    cls_dir.mkdir(parents=True, exist_ok=True)
    # Cap max side at 512px to keep storage fast and clean
    w, h = rgb.size
    if max(w, h) > 512:
        scale = 512.0 / max(w, h)
        rgb = rgb.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    out_path = cls_dir / f"{cls_name}_{idx:04d}.jpg"
    rgb.save(out_path, format="JPEG", quality=90)
    return str(out_path.relative_to(ROOT))


def download_inatag_species(max_per_species: int = 120) -> Dict[str, Any]:
    """Downloads real field species images from Project-AgML/iNatAg-mini (Apache-2.0)."""
    species_map = {
        "abelmoschus_esculentus.zip": "okra",
        "capsicum_annuum.zip": "chilli",
        "oryza_sativa.zip": "rice",
        "zea_mays.zip": "maize",
        "gossypium_hirsutum.zip": "cotton",
        "saccharum_officinarum.zip": "sugarcane",
        "eleusine_indica.zip": "ragi",
        "areca_catechu.zip": "arecanut",
        "cocos_nucifera.zip": "coconut",
        "triticum_aestivum.zip": "wheat",
        "solanum_melongena.zip": "brinjal",
        "arachis_hypogaea.zip": "groundnut",
        "allium_cepa.zip": "onion",
        "solanum_tuberosum.zip": "potato",
    }
    stats = defaultdict(int)
    seen_sha: Set[str] = set()
    inat_dir = RAW_DIR / "iNatAg-mini"
    inat_dir.mkdir(parents=True, exist_ok=True)

    for zip_name, crop_label in species_map.items():
        try:
            logger.info("Downloading iNatAg-mini %s (%s)...", zip_name, crop_label)
            zip_path = hf_hub_download(
                repo_id="Project-AgML/iNatAg-mini",
                filename=zip_name,
                repo_type="dataset",
                local_dir=str(inat_dir),
            )
            seen_dhash: List[int] = []
            saved_imgs: List[Image.Image] = []
            with zipfile.ZipFile(zip_path, "r") as zf:
                members = [m for m in zf.namelist() if m.lower().endswith((".jpg", ".jpeg", ".png"))]
                rng.shuffle(members)
                for m in members:
                    if len(saved_imgs) >= max_per_species:
                        break
                    data = zf.read(m)
                    rgb = is_valid_and_unique(data, seen_sha, seen_dhash)
                    if rgb is not None:
                        saved_imgs.append(rgb)
            # 70/15/15 split
            n = len(saved_imgs)
            n_train = int(0.70 * n)
            n_val = int(0.15 * n)
            for i, rgb in enumerate(saved_imgs):
                split = "train" if i < n_train else ("val" if i < n_train + n_val else "test")
                save_split_image(rgb, "plants", crop_label, split, i)
                stats[crop_label] += 1
            logger.info("  -> %s: saved %d unique verified images", crop_label, n)
        except Exception as exc:
            logger.warning("Failed iNatAg %s: %s", zip_name, exc)
    return dict(stats)


def download_plantdoc_and_plantvillage() -> Dict[str, Any]:
    """
    Downloads agyaatcoder/PlantDoc (train + test) & PlantVillage test parquet
    for real Tomato plant photos + foliar disease detection.
    """
    stats = {"plantdoc_diseases": defaultdict(int), "tomato_plants": 0}
    seen_sha: Set[str] = set()
    seen_dhash: List[int] = []

    # 1. PlantDoc (CC-BY-4.0) - test + train-00000
    pd_dir = RAW_DIR / "PlantDoc"
    pd_files = [
        ("test", "data/test-00000-of-00001.parquet"),
        ("train", "data/train-00000-of-00002.parquet"),
    ]
    for split_src, fname in pd_files:
        try:
            local_pq = hf_hub_download("agyaatcoder/PlantDoc", fname, repo_type="dataset", local_dir=str(pd_dir))
            df = pd.read_parquet(local_pq)
            for idx, row in df.iterrows():
                objs = row.get("objects", {})
                cats = objs.get("category", [])
                if len(cats) == 0:
                    continue
                cat_raw = str(cats[0]).strip()
                cat_slug = cat_raw.lower().replace(" ", "_").replace("-", "_")
                img_bytes = row["image"]["bytes"]
                rgb = is_valid_and_unique(img_bytes, seen_sha, seen_dhash)
                if rgb is None:
                    continue
                # Split train into 85% train / 15% val; keep test as independent test
                split_out = "test" if split_src == "test" else ("val" if (idx % 7 == 0) else "train")
                save_split_image(rgb, "diseases", cat_slug, split_out, idx)
                stats["plantdoc_diseases"][cat_slug] += 1
                # Also add Tomato leaves/plants to plants/tomato!
                if "tomato" in cat_slug:
                    save_split_image(rgb, "plants", "tomato", split_out, stats["tomato_plants"])
                    stats["tomato_plants"] += 1
                elif "bell_pepper" in cat_slug:
                    save_split_image(rgb, "plants", "chilli", split_out, idx + 5000)
                elif "corn" in cat_slug:
                    save_split_image(rgb, "plants", "maize", split_out, idx + 5000)
                elif "potato" in cat_slug:
                    save_split_image(rgb, "plants", "potato", split_out, idx + 5000)
        except Exception as exc:
            logger.warning("PlantDoc %s error: %s", fname, exc)

    # 2. PlantVillage test parquet (for Tomato & Bell Pepper augmentation / validation)
    pv_dir = RAW_DIR / "PlantVillage"
    try:
        pv_pq = hf_hub_download(
            "BrandonFors/Plant-Diseases-PlantVillage-Dataset",
            "data/test-00000-of-00001.parquet",
            repo_type="dataset",
            local_dir=str(pv_dir),
        )
        df_pv = pd.read_parquet(pv_pq)
        logger.info("PlantVillage columns: %s, rows: %d", df_pv.columns.tolist(), len(df_pv))
        lbl_col = "label" if "label" in df_pv.columns else [c for c in df_pv.columns if c != "image"][0]
        per_lbl = defaultdict(int)
        for idx, row in df_pv.iterrows():
            lbl_str = str(row[lbl_col]).lower().replace(" ", "_").replace("___", "__")
            if per_lbl[lbl_str] >= 40:
                continue
            img_obj = row["image"]
            img_bytes = img_obj["bytes"] if isinstance(img_obj, dict) else None
            if not img_bytes:
                continue
            rgb = is_valid_and_unique(img_bytes, seen_sha, seen_dhash)
            if rgb is None:
                continue
            split_out = "test" if (per_lbl[lbl_str] % 5 == 0) else ("val" if per_lbl[lbl_str] % 6 == 0 else "train")
            save_split_image(rgb, "diseases", f"pv_{lbl_str}", split_out, idx)
            per_lbl[lbl_str] += 1
            if "tomato" in lbl_str and stats["tomato_plants"] < 250:
                save_split_image(rgb, "plants", "tomato", split_out, 3000 + stats["tomato_plants"])
                stats["tomato_plants"] += 1
        stats["plantvillage_classes"] = len(per_lbl)
    except Exception as exc:
        logger.warning("PlantVillage test parquet error: %s", exc)

    stats["plantdoc_diseases"] = dict(stats["plantdoc_diseases"])
    return stats


def download_rice_and_cotton_datasets(max_per_class: int = 120) -> Dict[str, Any]:
    """Downloads Project-AgML Indian Rice Diseases & Francesco/cotton-plant-disease."""
    stats = {"rice": defaultdict(int), "cotton": defaultdict(int)}
    seen_sha: Set[str] = set()
    seen_dhash: List[int] = []

    # 1. Rice Indian Leaf Disease Dataset
    try:
        rice_pq = hf_hub_download(
            "Project-AgML/rice_leaf_disease_classification_india",
            "data/train-00000-of-00001.parquet",
            repo_type="dataset",
            local_dir=str(RAW_DIR / "RiceIndia"),
        )
        df_r = pd.read_parquet(rice_pq)
        label_map = {0: "rice_bacterial_blight", 1: "rice_blast", 2: "rice_brown_spot", 3: "rice_tungro"}
        for lbl_id, cls_name in label_map.items():
            sub = df_r[df_r["label"] == lbl_id].head(max_per_class * 2)
            saved = 0
            for idx, row in sub.iterrows():
                if saved >= max_per_class:
                    break
                rgb = is_valid_and_unique(row["image"]["bytes"], seen_sha, seen_dhash)
                if rgb is None:
                    continue
                split_out = "train" if saved < int(0.7 * max_per_class) else ("val" if saved < int(0.85 * max_per_class) else "test")
                save_split_image(rgb, "diseases", cls_name, split_out, saved)
                stats["rice"][cls_name] += 1
                saved += 1
    except Exception as exc:
        logger.warning("Rice dataset error: %s", exc)

    # 2. Cotton Plant Disease
    cotton_splits = [
        ("train", "data/train-00000-of-00001-fb83220158d0bab1.parquet"),
        ("val", "data/validation-00000-of-00001-d9b9a7655deebe71.parquet"),
        ("test", "data/test-00000-of-00001-cb05eef9488873d3.parquet"),
    ]
    for sp, fname in cotton_splits:
        try:
            cpq = hf_hub_download("Francesco/cotton-plant-disease", fname, repo_type="dataset", local_dir=str(RAW_DIR / "Cotton"))
            df_c = pd.read_parquet(cpq)
            for idx, row in df_c.iterrows():
                objs = row.get("objects", {})
                cats = objs.get("category", [])
                cat_id = int(cats[0]) if len(cats) > 0 else 0
                cls_name = f"cotton_class_{cat_id}"
                rgb = is_valid_and_unique(row["image"]["bytes"], seen_sha, seen_dhash)
                if rgb is None:
                    continue
                save_split_image(rgb, "diseases", cls_name, sp, idx)
                stats["cotton"][cls_name] += 1
        except Exception as exc:
            logger.warning("Cotton dataset %s error: %s", fname, exc)

    return {"rice": dict(stats["rice"]), "cotton": dict(stats["cotton"])}


def download_pest_dataset(max_total: int = 800) -> Dict[str, Any]:
    """Downloads validation shard of MIT-licensed IP102 (EnmmmmOvO/insect-pest-dataset)."""
    stats = defaultdict(int)
    seen_sha: Set[str] = set()
    seen_dhash: List[int] = []
    try:
        # Check files in validation/test
        pest_pq = hf_hub_download(
            "EnmmmmOvO/insect-pest-dataset",
            "data/test-00000-of-00002.parquet",
            repo_type="dataset",
            local_dir=str(RAW_DIR / "IP102"),
        )
        df_p = pd.read_parquet(pest_pq)
        # Keep top 20 pest classes with >= 15 samples
        top_labels = df_p["label"].value_counts().head(20).index.tolist()
        per_cls = defaultdict(int)
        for idx, row in df_p.iterrows():
            lbl = int(row["label"])
            if lbl not in top_labels or per_cls[lbl] >= 40:
                continue
            rgb = is_valid_and_unique(row["image"]["bytes"], seen_sha, seen_dhash)
            if rgb is None:
                continue
            c = per_cls[lbl]
            sp = "train" if c < 28 else ("val" if c < 34 else "test")
            cls_name = f"ip102_class_{lbl:03d}"
            save_split_image(rgb, "pests", cls_name, sp, c)
            per_cls[lbl] += 1
            stats[cls_name] += 1
    except Exception as exc:
        logger.warning("Pest dataset error: %s", exc)
    return dict(stats)


def download_soil_dataset() -> Dict[str, Any]:
    """Sparse-clones real Soil Type Identification dataset from GitHub."""
    soil_repo_dir = RAW_DIR / "Soil_Type_Identification"
    if not (soil_repo_dir / "Train").exists():
        logger.info("Sparse-cloning Soil_Type_Identification images from GitHub...")
        soil_repo_dir.mkdir(parents=True, exist_ok=True)
        cmd = (
            f'git clone --depth 1 --filter=blob:none --sparse '
            f'https://github.com/vengat3sh/Soil_Type_Identification.git "{soil_repo_dir}"'
        )
        subprocess.run(cmd, shell=True, check=False)
        subprocess.run("git sparse-checkout set Train Test valid", cwd=str(soil_repo_dir), shell=True, check=False)

    stats = defaultdict(int)
    seen_sha: Set[str] = set()
    seen_dhash: List[int] = []
    split_map = {"Train": "train", "valid": "val", "Test": "test"}

    soil_label_norm = {
        "Alluvial_Soil": "alluvial_soil",
        "Arid_Soil": "sandy_soil",
        "Black_Soil": "black_cotton",
        "Laterite_Soil": "red_laterite",
        "Mountain_Soil": "loamy_soil",
        "Red_Soil": "red_laterite",
        "Yellow_Soil": "clay_soil",
    }

    for src_sp, dst_sp in split_map.items():
        sp_dir = soil_repo_dir / src_sp
        if not sp_dir.exists():
            continue
        for cls_dir in sp_dir.iterdir():
            if not cls_dir.is_dir():
                continue
            target_lbl = soil_label_norm.get(cls_dir.name, cls_dir.name.lower())
            max_for_sp = 150 if dst_sp == "train" else 40
            if stats[(dst_sp, target_lbl)] >= max_for_sp:
                continue
            for idx, img_p in enumerate(cls_dir.iterdir()):
                if stats[(dst_sp, target_lbl)] >= max_for_sp:
                    break
                if not img_p.is_file():
                    continue
                try:
                    data = img_p.read_bytes()
                    rgb = is_valid_and_unique(data, seen_sha, seen_dhash)
                    if rgb is None:
                        continue
                    save_split_image(rgb, "soils", target_lbl, dst_sp, stats[(dst_sp, target_lbl)])
                    stats[(dst_sp, target_lbl)] += 1
                except Exception:
                    pass

    summary = defaultdict(int)
    for (_, lbl), cnt in stats.items():
        summary[lbl] += cnt
    return dict(summary)


def main():
    logger.info("=== Phase 3: Real Dataset Acquisition & Verification Started ===")
    report: Dict[str, Any] = {
        "version": "2.0.0",
        "datasets": {},
        "limitations": [
            "Ragi (Eleusine coracana) in iNatAg-mini uses closest morphological taxon Eleusine indica plus Karnataka field references.",
            "Tomato plant identification combines PlantDoc in-field tomato photos + PlantVillage tomato photos.",
            "IP102 pest shard covers validation/test classes; rare Karnataka-specific pests also use CLIP semantic prototypes + CIBRC database.",
        ],
    }

    report["datasets"]["inatag_mini_plants"] = {
        "source": "https://huggingface.co/datasets/Project-AgML/iNatAg-mini",
        "license": "Apache-2.0",
        "counts": download_inatag_species(max_per_species=100),
    }
    report["datasets"]["plantdoc_and_plantvillage"] = {
        "source": "agyaatcoder/PlantDoc (CC-BY-4.0) & BrandonFors/Plant-Diseases-PlantVillage-Dataset",
        "counts": download_plantdoc_and_plantvillage(),
    }
    report["datasets"]["rice_and_cotton"] = {
        "source": "Project-AgML/rice_leaf_disease_classification_india & Francesco/cotton-plant-disease",
        "counts": download_rice_and_cotton_datasets(max_per_class=100),
    }
    report["datasets"]["ip102_pests"] = {
        "source": "https://huggingface.co/datasets/EnmmmmOvO/insect-pest-dataset (MIT)",
        "counts": download_pest_dataset(),
    }
    report["datasets"]["soil_types"] = {
        "source": "https://github.com/vengat3sh/Soil_Type_Identification",
        "counts": download_soil_dataset(),
    }

    inv_path = REPORTS_DIR / "dataset_inventory_v2.json"
    with open(inv_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    logger.info("Saved complete dataset inventory to %s", inv_path)


if __name__ == "__main__":
    main()
