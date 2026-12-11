"""Nhập các căn cứ về bảo lưu quyền sở hữu."""
import json

from pymongo import MongoClient

from backend.app.paths import DATA_DIR
from backend.app.search.ownership_retention import ARTICLES, CIVIL_LAW


def import_sources():
    path = DATA_DIR / "bao_luu_quyen_so_huu.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    if tuple(record["article"] for record in records) != ARTICLES or any(
        record["law_number"] != CIVIL_LAW or record["_id"] != f"blds-91-art-{record['article']}"
        for record in records
    ):
        raise ValueError("Danh sách điều luật bổ sung không đúng.")
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        collection = client.legal_chatbot.legal_sources
        for record in records:
            collection.update_one(
                {"_id": record["_id"]},
                {"$setOnInsert": {key: value for key, value in record.items() if key != "_id"}},
                upsert=True,
            )
        print("Số bản ghi Bộ luật Dân sự đã có:", collection.count_documents({
            "_id": {"$in": [record["_id"] for record in records]},
            "content_type": "reviewed_article_summary",
        }))


if __name__ == "__main__":
    import_sources()
