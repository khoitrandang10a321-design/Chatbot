"""Import the project's curated FAQ and evaluation seed data."""
import json

from pymongo import MongoClient, UpdateOne

from backend.app.paths import DATA_DIR


def main():
    seed = {}
    for name in ("faq", "evaluation_cases"):
        rows = json.loads((DATA_DIR / f"{name}.json").read_text(encoding="utf-8"))
        ids = [row["_id"] for row in rows]
        if not rows or len(ids) != len(set(ids)):
            raise ValueError(f"Invalid seed IDs in {name}.json")
        seed[name] = rows

    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        for name, rows in seed.items():
            result = client.legal_chatbot[name].bulk_write([
                UpdateOne({"_id": row["_id"]},
                          {"$setOnInsert": {key: value for key, value in row.items() if key != "_id"}},
                          upsert=True)
                for row in rows
            ])
            print(f"{name}: {result.upserted_count} inserted; {len(rows)} seed records checked.")


if __name__ == "__main__":
    main()
