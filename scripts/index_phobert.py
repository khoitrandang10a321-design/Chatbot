"""Tạo hoặc làm mới vector FAQ trong MongoDB."""

import argparse

from pymongo import MongoClient

from backend.app.search.phobert_search import ENCODER_VERSION, VECTOR_FIELD, download_model, encode, fingerprint, variants


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Tải mô hình từ Hugging Face trước khi tạo vector")
    args = parser.parse_args()
    if args.download:
        download_model()
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        collection = client["legal_chatbot"]["faq"]
        records = list(collection.find({"status": "seed_demo"}))
        if not records:
            raise SystemExit("Không có FAQ mẫu để tạo vector.")
        pending = []
        for faq in records:
            index = faq.get(VECTOR_FIELD, {})
            if index.get("version") != ENCODER_VERSION or index.get("fingerprint") != fingerprint(faq):
                pending.append(faq)
        if pending:
            vectors = iter(encode([question for faq in pending for question in variants(faq)]))
            for faq in pending:
                collection.update_one(
                    {"_id": faq["_id"], "question": faq["question"], "paraphrases": faq["paraphrases"]},
                    {"$set": {VECTOR_FIELD: {
                        "version": ENCODER_VERSION, "fingerprint": fingerprint(faq),
                        "vectors": [next(vectors) for _ in variants(faq)],
                    }}},
                )
        count = collection.count_documents({"status": "seed_demo", f"{VECTOR_FIELD}.version": ENCODER_VERSION})
        print(f"PhoBERT: {count}/{len(records)} FAQ indexed.")


if __name__ == "__main__":
    main()
