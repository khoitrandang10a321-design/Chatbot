"""Bổ sung văn bản nguồn từ bản lưu đã đối chiếu vào MongoDB."""

import json

from backend.app.paths import DATA_DIR
from pymongo import MongoClient

source_path = DATA_DIR / "legal_corpus.json"
sources = json.loads(source_path.read_text(encoding="utf-8"))
expected = {266, 294, 295, 300, 301, 302, 303, 304, 305, 307}
if {source["article"] for source in sources} != expected or len(sources) != len(expected):
    raise SystemExit("Unexpected article list.")
for source in sources:
    if source["_id"] != f"ltm-113-art-{source['article']}" or len(source["text"].strip()) < 100:
        raise SystemExit("Invalid article record.")

with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
    collection = client["legal_chatbot"]["legal_sources"]
    for source in sources:
        data = {field: value for field, value in source.items() if field != "_id"}
        current = collection.find_one({"_id": source["_id"]}, {"text": 1})
        if current and current.get("text") and current["text"] != data["text"]:
            raise SystemExit(f"Existing article has a different full text: {source['_id']}")
        collection.update_one({"_id": source["_id"]}, {"$set": data}, upsert=True)

    for source in sources:
        stored = collection.find_one({"_id": source["_id"]})
        if not stored or stored["text"] != source["text"]:
            raise SystemExit(f"Could not verify article {source['article']}.")
    print(f"Verified {len(sources)} laws in MongoDB.")
