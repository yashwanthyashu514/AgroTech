"""
CLIP ViT-B/32 Local Multimodal Vision-Language Inference Engine (ONNX Runtime).
100% offline, zero external API keys.
Provides:
  1. 512-dim normalized semantic image embeddings (for trained classifiers & similarity)
  2. Zero-shot classification across 15+ crops, diseases, pests, beneficials & soils
  3. Out-of-Distribution (OOD) / unrelated non-agricultural photo rejection
"""
from __future__ import annotations

import html
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import re

import cv2
import numpy as np

try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False

logger = logging.getLogger(__name__)

CLIP_DIR = Path(__file__).resolve().parent.parent.parent / "backend" / "models_store" / "clip_vit_b32"
CLIP_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
CLIP_STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)


def _bytes_to_unicode() -> Dict[int, str]:
    bs = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, [chr(c) for c in cs]))


def _get_pairs(word: Tuple[str, ...]) -> set:
    pairs = set()
    prev_char = word[0]
    for char in word[1:]:
        pairs.add((prev_char, char))
        prev_char = char
    return pairs


class PureClipTokenizer:
    """Self-contained CLIP BPE tokenizer using vocab.json and merges.txt."""

    def __init__(self, vocab_path: Path, merges_path: Path):
        with open(vocab_path, "r", encoding="utf-8") as f:
            self.encoder: Dict[str, int] = json.load(f)
        self.byte_encoder = _bytes_to_unicode()
        with open(merges_path, "r", encoding="utf-8") as f:
            merges = f.read().splitlines()[1 : 49152 - 256 - 2 + 1]
        merges_tuples = [tuple(m.split()) for m in merges]
        self.bpe_ranks = dict(zip(merges_tuples, range(len(merges_tuples))))
        self.cache: Dict[str, str] = {
            "<|startoftext|>": "<|startoftext|>",
            "<|endoftext|>": "<|endoftext|>",
        }
        self.pat = re.compile(
            r"""<\|startoftext\|>|<\|endoftext\|>|'s|'t|'re|'ve|'m|'ll|'d|[\w]+|[0-9]|[^\s\w]+""",
            re.IGNORECASE,
        )
        self.sot_id = self.encoder.get("<|startoftext|>", 49406)
        self.eot_id = self.encoder.get("<|endoftext|>", 49407)

    def _bpe(self, token: str) -> str:
        if token in self.cache:
            return self.cache[token]
        word = tuple(token[:-1]) + (token[-1] + "</w>",)
        pairs = _get_pairs(word)
        if not pairs:
            return token + "</w>"
        while True:
            bigram = min(pairs, key=lambda pair: self.bpe_ranks.get(pair, float("inf")))
            if bigram not in self.bpe_ranks:
                break
            first, second = bigram
            new_word = []
            i = 0
            while i < len(word):
                try:
                    j = word.index(first, i)
                    new_word.extend(word[i:j])
                    i = j
                except ValueError:
                    new_word.extend(word[i:])
                    break
                if word[i] == first and i < len(word) - 1 and word[i + 1] == second:
                    new_word.append(first + second)
                    i += 2
                else:
                    new_word.append(word[i])
                    i += 1
            word = tuple(new_word)
            if len(word) == 1:
                break
            pairs = _get_pairs(word)
        out = " ".join(word)
        self.cache[token] = out
        return out

    def encode(self, text: str, max_length: int = 77) -> np.ndarray:
        text = html.unescape(html.unescape(text))
        text = re.sub(r"\s+", " ", text).strip().lower()
        bpe_tokens: List[int] = [self.sot_id]
        for token in re.findall(self.pat, text):
            encoded = "".join(self.byte_encoder[b] for b in token.encode("utf-8"))
            for bpe_tok in self._bpe(encoded).split(" "):
                if bpe_tok in self.encoder:
                    bpe_tokens.append(self.encoder[bpe_tok])
        bpe_tokens = bpe_tokens[: max_length - 1]
        bpe_tokens.append(self.eot_id)
        if len(bpe_tokens) < max_length:
            bpe_tokens.extend([self.eot_id] * (max_length - len(bpe_tokens)))
        return np.array(bpe_tokens, dtype=np.int64)


# Prompt banks for domain grounding & OOD verification
PLANT_PROMPTS: Dict[str, List[str]] = {
    "tomato": [
        "a photo of a tomato plant with round red or green tomato fruits and serrated leaves",
        "a photo of tomato crop leaves in a farm",
    ],
    "chilli": [
        "a photo of a chilli pepper plant with slender elongated green or red chilli pods",
        "a photo of hot chili pepper crop with narrow leaves and hanging peppers",
    ],
    "okra": [
        "a photo of an okra ladyfinger plant with upright ribbed green okra pods and broad lobed leaves",
        "a photo of bhendi lady's finger vegetable pods growing on plant",
    ],
    "rice": [
        "a photo of rice paddy field crop with narrow grassy leaves and golden grain panicles",
        "a close-up photo of rice paddy leaves",
    ],
    "maize": [
        "a photo of maize corn crop with broad ribbon leaves, central midrib, tassel or corn cob",
        "a photo of a corn plant in an agricultural field",
    ],
    "cotton": [
        "a photo of a cotton plant with white fluffy cotton bolls and broad lobed green leaves",
        "a photo of cotton crop leaves in a field",
    ],
    "sugarcane": [
        "a photo of tall sugarcane stalks with thick jointed canes and long narrow sword leaves",
    ],
    "ragi": [
        "a photo of finger millet ragi crop with finger-like digitate grain spikes and narrow grass leaves",
    ],
    "arecanut": [
        "a photo of tall slender arecanut betelnut palm tree with hanging cluster of nuts and fronds",
    ],
    "coconut": [
        "a photo of coconut palm tree with large pinnate fronds and green or brown coconuts",
    ],
    "wheat": [
        "a photo of wheat crop with golden or green bearded spike earheads in a farm",
    ],
    "brinjal": [
        "a photo of brinjal eggplant plant with purple or green eggplants and broad hairy leaves",
    ],
    "groundnut": [
        "a photo of groundnut peanut crop with four-leaf clover-like foliage and pods",
    ],
    "onion": [
        "a photo of onion crop with hollow cylindrical green tubular leaves and bulbs",
    ],
    "potato": [
        "a photo of potato plant foliage with compound leaves or potato tubers",
    ],
}

OOD_NON_AGRI_PROMPTS: List[str] = [
    "a photo of a car, truck, motorcycle or vehicle on a road",
    "a selfie portrait of a human face indoors",
    "a computer screenshot of a website, chat app, text document or code",
    "a photo of a building, room furniture, electronics, laptop or phone",
    "a plain blank solid color image or abstract logo graphic",
]

PEST_PROMPTS: Dict[str, List[str]] = {
    "fall_armyworm": ["a photo of fall armyworm caterpillar larva feeding inside corn whorl leaves"],
    "pink_bollworm": ["a photo of pink bollworm larva damaging cotton boll lint"],
    "fruit_borer": ["a photo of helicoverpa green or brown caterpillar fruit borer boring into tomato or pod"],
    "stem_borer": ["a photo of stem borer caterpillar or dead heart damage on rice or sugarcane stem"],
    "rhinoceros_beetle": ["a photo of large black horned rhinoceros beetle on coconut or palm"],
    "whitefly": ["a photo of tiny whiteflies or aphids clustered under a plant leaf"],
    "beneficial_ladybird": ["a photo of a beneficial red spotted ladybird ladybug beetle on a leaf"],
    "beneficial_honeybee": ["a photo of a beneficial honeybee pollinating a crop flower"],
    "beneficial_spider": ["a photo of a beneficial garden spider or praying mantis on a crop plant"],
}

SOIL_PROMPTS: Dict[str, List[str]] = {
    "black_cotton": ["a close-up photo of dark black cotton clay soil with deep shrinkage cracks"],
    "red_laterite": ["a close-up photo of reddish-brown red laterite or red sandy loam soil"],
    "sandy_soil": ["a close-up photo of light tan pale coarse sandy soil grains"],
    "clay_soil": ["a close-up photo of dense wet sticky fine-textured clay soil"],
    "loamy_soil": ["a close-up photo of rich dark brown crumbly loamy fertile topsoil"],
    "alluvial_soil": ["a close-up photo of smooth grey-brown river alluvial silt soil"],
}


class ClipEngine:
    """Thread-safe singleton wrapper around CLIP ViT-B/32 ONNX models."""

    def __init__(self) -> None:
        self._loaded = False
        self._available = False
        self._vision_sess = None
        self._text_sess = None
        self._tokenizer: Optional[PureClipTokenizer] = None
        self._prompt_cache: Dict[str, Tuple[List[str], np.ndarray]] = {}

    def load(self) -> bool:
        if self._loaded:
            return self._available
        self._loaded = True
        if not ONNX_AVAILABLE:
            return False
        vis_path = CLIP_DIR / "onnx" / "vision_model_quantized.onnx"
        txt_path = CLIP_DIR / "onnx" / "text_model_quantized.onnx"
        vocab_path = CLIP_DIR / "vocab.json"
        merges_path = CLIP_DIR / "merges.txt"
        if not (vis_path.exists() and txt_path.exists() and vocab_path.exists() and merges_path.exists()):
            logger.warning("CLIP ONNX assets not found in %s", CLIP_DIR)
            return False
        try:
            self._vision_sess = ort.InferenceSession(str(vis_path))
            self._text_sess = ort.InferenceSession(str(txt_path))
            self._tokenizer = PureClipTokenizer(vocab_path, merges_path)
            self._available = True
            logger.info("Loaded CLIP ViT-B/32 ONNX vision + text models.")
        except Exception as exc:
            logger.warning("Failed to load CLIP ONNX models: %s", exc)
            self._available = False
        return self._available

    def encode_image(self, bgr: np.ndarray) -> Optional[np.ndarray]:
        if not self.load() or bgr is None:
            return None
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        # Resize shortest edge to 224, then center crop 224x224
        scale = 224.0 / float(min(h, w))
        new_w, new_h = max(224, int(round(w * scale))), max(224, int(round(h * scale)))
        resized = cv2.resize(rgb, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        y0 = max(0, (new_h - 224) // 2)
        x0 = max(0, (new_w - 224) // 2)
        cropped = resized[y0 : y0 + 224, x0 : x0 + 224]
        x = cropped.astype(np.float32) / 255.0
        x = (x - CLIP_MEAN) / CLIP_STD
        x = np.transpose(x, (2, 0, 1))[None, ...]
        inp_name = self._vision_sess.get_inputs()[0].name
        emb = self._vision_sess.run(None, {inp_name: x})[0][0]
        norm = np.linalg.norm(emb) + 1e-8
        return (emb / norm).astype(np.float32)

    def encode_texts(self, texts: List[str]) -> Optional[np.ndarray]:
        if not self.load() or not texts:
            return None
        ids = np.stack([self._tokenizer.encode(t) for t in texts], axis=0)
        inp_name = self._text_sess.get_inputs()[0].name
        emb = self._text_sess.run(None, {inp_name: ids})[0]
        norms = np.linalg.norm(emb, axis=-1, keepdims=True) + 1e-8
        return (emb / norms).astype(np.float32)

    def _get_bank_embeddings(self, bank_name: str, prompt_dict: Dict[str, List[str]]) -> Tuple[List[str], np.ndarray]:
        if bank_name in self._prompt_cache:
            return self._prompt_cache[bank_name]
        labels: List[str] = []
        class_vecs: List[np.ndarray] = []
        all_texts: List[str] = []
        slices: List[Tuple[str, int, int]] = []
        for label, plist in prompt_dict.items():
            start = len(all_texts)
            all_texts.extend(plist)
            slices.append((label, start, len(all_texts)))
        embs = self.encode_texts(all_texts)
        if embs is None:
            return [], np.zeros((0, 512), dtype=np.float32)
        for label, s_idx, e_idx in slices:
            mean_vec = embs[s_idx:e_idx].mean(axis=0)
            mean_vec = mean_vec / (np.linalg.norm(mean_vec) + 1e-8)
            labels.append(label)
            class_vecs.append(mean_vec)
        mat = np.stack(class_vecs, axis=0)
        self._prompt_cache[bank_name] = (labels, mat)
        return labels, mat

    def zero_shot_classify(
        self,
        img_emb: np.ndarray,
        bank_name: str,
        prompt_dict: Dict[str, List[str]],
        temperature: float = 0.04,
    ) -> List[Tuple[str, float, float]]:
        """
        Returns sorted [(label, softmax_prob, raw_cosine_sim), ...].
        """
        labels, mat = self._get_bank_embeddings(bank_name, prompt_dict)
        if not labels:
            return []
        sims = mat @ img_emb
        scaled = (sims - np.max(sims)) / temperature
        probs = np.exp(scaled) / np.sum(np.exp(scaled))
        ranked = sorted(
            [(labels[i], float(probs[i]), float(sims[i])) for i in range(len(labels))],
            key=lambda item: item[1],
            reverse=True,
        )
        return ranked

    def check_ood_non_agricultural(self, img_emb: np.ndarray) -> Tuple[bool, float, str]:
        """
        Compares max similarity against agricultural concepts vs non-agricultural OOD concepts.
        Returns (is_ood, best_agri_sim, best_ood_label).
        """
        if not self.load() or img_emb is None:
            return False, 0.30, ""
        # Check agri banks
        agri_sims = []
        for bname, pdict in [("plants", PLANT_PROMPTS), ("pests", PEST_PROMPTS), ("soils", SOIL_PROMPTS)]:
            _, mat = self._get_bank_embeddings(bname, pdict)
            if len(mat):
                agri_sims.append(float(np.max(mat @ img_emb)))
        best_agri = max(agri_sims) if agri_sims else 0.0

        if "ood" not in self._prompt_cache:
            ood_mat = self.encode_texts(OOD_NON_AGRI_PROMPTS)
            self._prompt_cache["ood"] = (OOD_NON_AGRI_PROMPTS, ood_mat)
        ood_labels, ood_mat = self._prompt_cache["ood"]
        ood_sims = ood_mat @ img_emb
        top_ood_idx = int(np.argmax(ood_sims))
        best_ood = float(ood_sims[top_ood_idx])

        # Flag as unrelated if non-agri cosine exceeds best agri cosine by margin, or agri similarity is very weak
        is_ood = (best_ood > best_agri + 0.025) or (best_agri < 0.175)
        return is_ood, best_agri, ood_labels[top_ood_idx]


clip_engine = ClipEngine()
