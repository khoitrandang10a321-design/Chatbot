"""Import and index the reviewed sales-of-goods article corpus."""
import json

from backend.app.paths import DATA_DIR
from pymongo import MongoClient, UpdateOne

from backend.app.search.law_search import build_index

corpus = json.loads((DATA_DIR / "mua_ban_hang_hoa.json").read_text(encoding="utf-8"))
assert {row["article"] for row in corpus} == {3, 24, 266, *range(34, 63), *range(292, 320)}
assert len(corpus) == 60

with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
    collection = client.legal_chatbot.legal_sources
    keys = [row["_id"] for row in corpus]
    by_id = {row["_id"]: row for row in collection.find({"_id": {"$in": keys}}, {"text": 1})}
    conflicts = [row["_id"] for row in corpus if (old := by_id.get(row["_id"], {}).get("text")) and
                 " ".join(old.split()) != " ".join(row["text"].split())]
    if conflicts:
        raise ValueError(f"Conflicting article text: {conflicts}")
    result = collection.bulk_write([
        UpdateOne({"_id": row["_id"]}, {"$setOnInsert": {k: v for k, v in row.items() if k != "_id"}}, upsert=True)
        for row in corpus
    ])
    assert collection.count_documents({"_id": {"$in": keys}, "text": {"$type": "string"}}) == len(keys)
    print(f"Articles added: {result.upserted_count}; canonical articles found: {len(keys)}", flush=True)
    print(f"Articles indexed: {build_index(collection)}", flush=True)
