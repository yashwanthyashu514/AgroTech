# Independent Vision Model Evaluation Report (Held-Out Test Splits)
Generated: 2026-12-07 19:02:40
Backbone: `CLIP ViT-B/32` 512-dim Normalized Embeddings + Calibrated LogisticRegression

## Domain: `plants`
- Classes: 15 | Train: 1250 | Val: 296 | Held-Out Test: 338
- Validation Accuracy: 78.38%
- **Held-Out Test Accuracy:** 79.59%
- **Weighted Precision:** 80.46%
- **Weighted Recall:** 79.59%
- **Weighted F1-Score:** 79.61%

## Domain: `diseases`
- Classes: 71 | Train: 2416 | Val: 477 | Held-Out Test: 718
- Validation Accuracy: 81.76%
- **Held-Out Test Accuracy:** 76.32%
- **Weighted Precision:** 75.77%
- **Weighted Recall:** 76.32%
- **Weighted F1-Score:** 75.19%

## Domain: `pests`
- Classes: 20 | Train: 560 | Val: 120 | Held-Out Test: 120
- Validation Accuracy: 57.50%
- **Held-Out Test Accuracy:** 55.83%
- **Weighted Precision:** 56.35%
- **Weighted Recall:** 55.83%
- **Weighted F1-Score:** 55.06%

## Domain: `soils`
- Classes: 6 | Train: 720 | Val: 293 | Held-Out Test: 147
- Validation Accuracy: 90.78%
- **Held-Out Test Accuracy:** 90.48%
- **Weighted Precision:** 93.04%
- **Weighted Recall:** 90.48%
- **Weighted F1-Score:** 91.43%
