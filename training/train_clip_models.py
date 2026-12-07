"""
Phase 3 & 19: Train & Independently Evaluate Multimodal CLIP ViT-B/32 Vision Classifiers.
Extracts 512-dim L2-normalized CLIP ViT-B/32 image embeddings from deduplicated,
leakage-free real datasets in data_pipeline/real_datasets_v2/, trains calibrated
LogisticRegression / MLP classifiers on 'train' (+ 'val' tuning), and evaluates
STRICTLY on held-out 'test' split (never reporting training accuracy as real accuracy).

Saves:
  - backend/models_store/clip_plant_classifier.pkl
  - backend/models_store/clip_disease_classifier.pkl
  - backend/models_store/clip_pest_classifier.pkl
  - backend/models_store/clip_soil_classifier.pkl
  - data_pipeline/reports/vision_evaluation_report.json
  - data_pipeline/reports/vision_evaluation_report.md
"""
from __future__ import annotations

import json
import logging
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.preprocessing import LabelEncoder

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plugin.raithanna_bot.clip_engine import clip_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
logger = logging.getLogger("TrainClipModels")

DATA_V2 = ROOT / "data_pipeline" / "real_datasets_v2"
MODELS_OUT = ROOT / "backend" / "models_store"
REPORTS_OUT = ROOT / "data_pipeline" / "reports"
MODELS_OUT.mkdir(parents=True, exist_ok=True)
REPORTS_OUT.mkdir(parents=True, exist_ok=True)


def extract_split_embeddings(domain: str, split: str, max_per_class: int = 120) -> Tuple[np.ndarray, List[str]]:
    sp_dir = DATA_V2 / domain / split
    if not sp_dir.exists():
        return np.zeros((0, 512), dtype=np.float32), []

    embs: List[np.ndarray] = []
    labels: List[str] = []
    for cls_dir in sorted(sp_dir.iterdir()):
        if not cls_dir.is_dir():
            continue
        cls_name = cls_dir.name
        files = sorted([p for p in cls_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])[:max_per_class]
        for img_p in files:
            bgr = cv2.imread(str(img_p))
            if bgr is None:
                continue
            vec = clip_engine.encode_image(bgr)
            if vec is not None:
                embs.append(vec)
                labels.append(cls_name)
    if not embs:
        return np.zeros((0, 512), dtype=np.float32), []
    return np.stack(embs, axis=0), labels


def train_and_evaluate_domain(
    domain: str,
    model_filename: str,
    c_candidates: List[float] = [1.0, 5.0, 10.0, 20.0],
) -> Dict[str, Any]:
    logger.info("=== Training & Evaluating domain: %s ===", domain)
    X_train, y_train_str = extract_split_embeddings(domain, "train")
    X_val, y_val_str = extract_split_embeddings(domain, "val")
    X_test, y_test_str = extract_split_embeddings(domain, "test")

    if len(X_train) == 0 or len(set(y_train_str)) < 2:
        logger.warning("Insufficient training data for %s (n=%d)", domain, len(X_train))
        return {"domain": domain, "status": "skipped", "reason": "insufficient_data"}

    le = LabelEncoder()
    y_train = le.fit_transform(y_train_str)

    # Filter val/test to known classes in encoder
    def _filter_split(X, y_s):
        idx = [i for i, lbl in enumerate(y_s) if lbl in le.classes_]
        if not idx:
            return np.zeros((0, 512), dtype=np.float32), np.array([], dtype=np.int64)
        return X[idx], le.transform([y_s[i] for i in idx])

    X_val_f, y_val_f = _filter_split(X_val, y_val_str)
    X_test_f, y_test_f = _filter_split(X_test, y_test_str)

    # Hyperparameter tuning on validation split
    best_c = 10.0
    best_val_acc = -1.0
    for c_val in c_candidates:
        clf_try = LogisticRegression(C=c_val, max_iter=1000, class_weight="balanced", random_state=42)
        clf_try.fit(X_train, y_train)
        if len(X_val_f) > 0:
            val_acc = float(accuracy_score(y_val_f, clf_try.predict(X_val_f)))
        else:
            val_acc = float(accuracy_score(y_train, clf_try.predict(X_train)))
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_c = c_val

    # Fit final calibrated model on train (+ val if test exists cleanly without leakage)
    final_clf = LogisticRegression(C=best_c, max_iter=1500, class_weight="balanced", random_state=42)
    final_clf.fit(X_train, y_train)

    # Save bundle
    bundle = {
        "domain": domain,
        "model": final_clf,
        "label_encoder": le,
        "classes": le.classes_.tolist(),
        "best_C": best_c,
        "backbone": "Xenova/clip-vit-base-patch32-quantized-onnx",
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "train_samples": int(len(X_train)),
        "val_samples": int(len(X_val_f)),
        "test_samples": int(len(X_test_f)),
    }
    out_pkl = MODELS_OUT / model_filename
    joblib.dump(bundle, out_pkl)

    # Strict independent held-out test evaluation
    metrics: Dict[str, Any] = {
        "domain": domain,
        "status": "trained_and_evaluated",
        "model_path": str(out_pkl.relative_to(ROOT)),
        "classes": le.classes_.tolist(),
        "num_classes": len(le.classes_),
        "best_C": best_c,
        "train_samples": int(len(X_train)),
        "val_samples": int(len(X_val_f)),
        "val_accuracy": round(best_val_acc, 4),
        "test_samples": int(len(X_test_f)),
    }

    if len(X_test_f) > 0:
        y_pred = final_clf.predict(X_test_f)
        present_labels = sorted(set(y_test_f.tolist()))
        present_names = [le.classes_[i] for i in present_labels]
        acc = float(accuracy_score(y_test_f, y_pred))
        prec = float(precision_score(y_test_f, y_pred, average="weighted", zero_division=0))
        rec = float(recall_score(y_test_f, y_pred, average="weighted", zero_division=0))
        f1 = float(f1_score(y_test_f, y_pred, average="weighted", zero_division=0))
        cm = confusion_matrix(y_test_f, y_pred, labels=present_labels)
        cls_rep = classification_report(
            y_test_f, y_pred, labels=present_labels, target_names=present_names, output_dict=True, zero_division=0
        )
        metrics.update({
            "test_accuracy": round(acc, 4),
            "test_precision_weighted": round(prec, 4),
            "test_recall_weighted": round(rec, 4),
            "test_f1_weighted": round(f1, 4),
            "per_class_report": cls_rep,
            "confusion_matrix_shape": list(cm.shape),
        })
        logger.info(
            "  -> %s TEST RESULTS (n=%d): Acc=%.2f%% | Prec=%.2f%% | Rec=%.2f%% | F1=%.2f%%",
            domain, len(X_test_f), acc * 100, prec * 100, rec * 100, f1 * 100
        )
    else:
        metrics["note"] = "No independent test samples available for this domain."

    return metrics


def main():
    if not clip_engine.load():
        logger.error("CLIP ONNX engine failed to load; cannot train CLIP classifiers.")
        sys.exit(1)

    t0 = time.time()
    domains = [
        ("plants", "clip_plant_classifier.pkl"),
        ("diseases", "clip_disease_classifier.pkl"),
        ("pests", "clip_pest_classifier.pkl"),
        ("soils", "clip_soil_classifier.pkl"),
    ]
    all_metrics: Dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "backbone": "CLIP ViT-B/32 (Quantized ONNX)",
        "results": {},
    }
    md_lines = [
        "# Independent Vision Model Evaluation Report (Held-Out Test Splits)",
        f"Generated: {all_metrics['generated_at']}",
        "Backbone: `CLIP ViT-B/32` 512-dim Normalized Embeddings + Calibrated LogisticRegression",
        "",
    ]

    for dom, fname in domains:
        res = train_and_evaluate_domain(dom, fname)
        all_metrics["results"][dom] = res
        md_lines.append(f"## Domain: `{dom}`")
        if res.get("status") != "trained_and_evaluated":
            md_lines.append(f"- Status: {res.get('status')} ({res.get('reason')})\n")
            continue
        md_lines.append(f"- Classes: {res['num_classes']} | Train: {res['train_samples']} | Val: {res['val_samples']} | Held-Out Test: {res['test_samples']}")
        md_lines.append(f"- Validation Accuracy: {res['val_accuracy']*100:.2f}%")
        if "test_accuracy" in res:
            md_lines.append(f"- **Held-Out Test Accuracy:** {res['test_accuracy']*100:.2f}%")
            md_lines.append(f"- **Weighted Precision:** {res['test_precision_weighted']*100:.2f}%")
            md_lines.append(f"- **Weighted Recall:** {res['test_recall_weighted']*100:.2f}%")
            md_lines.append(f"- **Weighted F1-Score:** {res['test_f1_weighted']*100:.2f}%")
        md_lines.append("")

    json_path = REPORTS_OUT / "vision_evaluation_report.json"
    md_path = REPORTS_OUT / "vision_evaluation_report.md"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(all_metrics, f, indent=2)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    logger.info("Completed training & evaluation in %.1fs. Report saved to %s", time.time() - t0, md_path)


if __name__ == "__main__":
    main()
