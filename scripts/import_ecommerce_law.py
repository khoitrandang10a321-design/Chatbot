"""Import all reviewed articles of Law 122/2025/QH15 and add local search vectors."""
import json

from backend.app.paths import DATA_DIR
from pymongo import MongoClient, UpdateOne

from backend.app.search.law_search import ECOM_LAW, build_index

path = DATA_DIR / "luat_thuong_mai_dien_tu_122.json"
records = json.loads(path.read_text(encoding="utf-8"))
assert [record["article"] for record in records] == list(range(1, 42))
assert all(record["law_number"] == ECOM_LAW for record in records)

with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
    collection = client.legal_chatbot.legal_sources
    keys = [record["_id"] for record in records]
    previous = {row["_id"]: row for row in collection.find({"_id": {"$in": keys}})}
    if any(old.get("text") and old["text"] != record["text"]
           for record in records if (old := previous.get(record["_id"]))):
        raise ValueError("Existing canonical text differs. Review the conflict before importing.")
    result = collection.bulk_write([
        UpdateOne({"_id": record["_id"]}, {"$setOnInsert": {k: v for k, v in record.items() if k != "_id"}}, upsert=True)
        for record in records
    ])
    assert collection.count_documents({"_id": {"$in": keys}, "text": {"$type": "string"}}) == 41
    print(f"Verified 41 articles; inserted {result.upserted_count}.", flush=True)
    assert build_index(collection, ECOM_LAW) == 41
    print("PhoBERT indexed all 41 articles.", flush=True)
