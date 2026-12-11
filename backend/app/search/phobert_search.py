"""Mã hóa câu hỏi tiếng Việt và tìm FAQ bằng PhoBERT chạy trên CPU."""

import hashlib
import json
import math
import re
from functools import lru_cache
from ..paths import CACHE_DIR

MODEL_NAME = "vinai/phobert-base"
ENCODER_VERSION = "phobert-base-underthesea-mask-mean-v1"
MODEL_CACHE = CACHE_DIR / "huggingface"
LOCAL_MODEL = MODEL_CACHE.parent / "phobert-base"
VECTOR_FIELD = "phobert"
STOP_WORDS = set(
    "ai bao bạn bên bị có cho của đã được đó gì hay khi không là lại"
    " làm một nào này nếu như phải ra rồi sao sẽ thì tôi trong và"
    " việc về với thể đang cần theo đến để cũng còn từ mình ta".split()
)


def variants(faq):
    return [faq["question"], *faq.get("paraphrases", [])]


def fingerprint(faq):
    payload = json.dumps(variants(faq), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@lru_cache(maxsize=1)
def _load_encoder():
    import torch
    from transformers import AutoModel, AutoTokenizer
    from underthesea import word_tokenize

    torch.set_num_threads(min(torch.get_num_threads(), 4))
    options = {"cache_dir": MODEL_CACHE, "local_files_only": True}
    model_path = LOCAL_MODEL if (LOCAL_MODEL / "pytorch_model.bin").is_file() else MODEL_NAME
    tokenizer = AutoTokenizer.from_pretrained(model_path, **options)
    model = AutoModel.from_pretrained(model_path, use_safetensors=False, **options).eval()
    return torch, tokenizer, model, word_tokenize


def download_model():
    """Fetch the public weights once, so chat requests can run offline."""
    from transformers import AutoModel, AutoTokenizer

    AutoTokenizer.from_pretrained(MODEL_NAME, cache_dir=MODEL_CACHE)
    AutoModel.from_pretrained(MODEL_NAME, cache_dir=MODEL_CACHE, use_safetensors=False)


def encode(texts):
    torch, tokenizer, model, segment = _load_encoder()
    rows = []
    for start in range(0, len(texts), 8):
        batch = [segment(text, format="text") for text in texts[start : start + 8]]
        tokens = tokenizer(batch, padding=True, truncation=True, max_length=256,
                           return_special_tokens_mask=True, return_tensors="pt")
        special = tokens.pop("special_tokens_mask")
        mask = (tokens["attention_mask"] * (1 - special)).unsqueeze(-1)
        with torch.inference_mode():
            hidden = model(**tokens).last_hidden_state
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1)
            rows.extend(torch.nn.functional.normalize(pooled).tolist())
    return rows


def _terms(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - STOP_WORDS


def search_faqs(collection, question, *, top_k=5):
    import numpy as np

    indexed = [
        (faq, index)
        for faq in collection.find({
            "status": "seed_demo", f"{VECTOR_FIELD}.version": ENCODER_VERSION,
            "match_phrases": {"$exists": False},
        })
        if (index := faq[VECTOR_FIELD])["fingerprint"] == fingerprint(faq)
        and len(index["vectors"]) == len(variants(faq))
    ]
    if not indexed:
        return []

    rows = np.asarray([row for _, index in indexed for row in index["vectors"]], dtype=np.float32)
    center = rows.mean(axis=0)
    vectors = rows - center
    query = np.asarray(encode([question])[0], dtype=np.float32) - center
    semantic = (vectors @ query) / np.maximum(np.linalg.norm(vectors, axis=1) * np.linalg.norm(query), 1e-8)

    terms = _terms(question)
    weights = {
        term: 1 + math.log((len(indexed) + 1) / (1 + sum(
            term in _terms(" ".join(variants(faq))) for faq, _ in indexed
        )))
        for term in terms
    }
    term_total = sum(weights.values()) or 1.0
    offset = 0
    matches = []
    for faq, _ in indexed:
        examples = variants(faq)
        keyword = [sum(weights[t] for t in terms & _terms(example)) / term_total for example in examples]
        scores = [0.75 * float(s) + 0.25 * k for s, k in zip(semantic[offset : offset + len(examples)], keyword)]
        best = max(range(len(examples)), key=scores.__getitem__)
        matches.append({"faq": faq, "score": scores[best],
                        "semantic": float(semantic[offset + best]), "lexical": keyword[best]})
        offset += len(examples)
    return sorted(matches, key=lambda item: item["score"], reverse=True)[:top_k]


def confident_match(matches):
    if not matches:
        return None
    best = matches[0]
    if best["score"] < 0.30 or best["semantic"] < 0.25 or best["lexical"] < 0.14:
        return None
    # With similar candidates, ask for more context rather than picking a legal answer.
    if len(matches) > 1 and best["score"] - matches[1]["score"] < 0.085:
        return None
    return best["faq"]

