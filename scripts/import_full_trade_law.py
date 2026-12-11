"""Import all 324 numbered entries of the consolidated Trade Law."""
import json

from backend.app.paths import DATA_DIR
from pymongo import MongoClient, UpdateOne

from backend.app.search.law_search import LAW, build_index


def main():
    path = DATA_DIR / "luat_thuong_mai_day_du.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    expected = list(range(1, 325))
    if [row["article"] for row in records] != expected or any(
        row["consolidation_number"] != LAW or row["_id"] != f"ltm-113-art-{row['article']}"
        for row in records
    ):
        raise ValueError("Invalid Trade Law corpus")

    faq = {
        "_id": "ltm-faq-thu-lao-moi-gioi",
        "status": "seed_demo",
        "topic": "moi_gioi_thuong_mai",
        "scope": "moi_gioi_thuong_mai",
        "question": "Bên môi giới có được nhận thù lao khi các bên chưa ký hợp đồng không?",
        "paraphrases": [
            "Một công ty thuê bên trung gian tìm khách mua hàng. Nếu hai bên được giới thiệu chưa ký hợp đồng, bên môi giới có quyền yêu cầu trả thù lao không?",
            "Đã giới thiệu khách nhưng chưa chốt hợp đồng, bên môi giới có được đòi tiền công không?",
            "Khi nào bên môi giới được hưởng thù lao môi giới thương mại?",
            "Bên trung gian tìm được khách nhưng hai bên chưa ký thì có phải trả hoa hồng môi giới không?",
        ],
        "required_facts": [],
        "answer": (
            "Thông thường, nếu hai bên được giới thiệu chưa ký hợp đồng với nhau, quyền hưởng thù lao "
            "môi giới chưa phát sinh. Nếu hợp đồng môi giới có thỏa thuận trả thù lao ở một mốc khác, "
            "hãy đối chiếu mốc và điều kiện thanh toán trong thỏa thuận đó (Điều 153).\n\n"
            "Chi phí môi giới hợp lý là khoản riêng. Trừ khi có thỏa thuận khác, bên được môi giới "
            "phải thanh toán các chi phí hợp lý đã phát sinh kể cả khi việc môi giới không thành (Điều 154)."
        ),
        "articles": [153, 154],
        "source_ids": [f"ltm-113-art-{number}" for number in (153, 154)],
        "source_url": records[152]["source_url"],
    }
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        db = client.legal_chatbot
        collection = db.legal_sources
        existing = {row["_id"]: row for row in collection.find({"consolidation_number": LAW})}
        for row in records:
            old = existing.get(row["_id"])
            if old and (old["title"] != row["title"] or old["text"].split() != row["text"].split()):
                raise ValueError(f"Conflicting source text: {row['_id']}")
        operations = []
        for row in records:
            fields = {key: value for key, value in row.items() if key != "_id"}
            if row["_id"] in existing:
                # Retain the text already used by linked FAQ and its vector.
                fields = {key: value for key, value in fields.items() if key not in {"title", "text"}}
            operations.append(UpdateOne({"_id": row["_id"]}, {"$set": fields}, upsert=True))
        result = collection.bulk_write(operations)
        if collection.distinct("article", {"consolidation_number": LAW}) != expected:
            raise RuntimeError("Trade Law coverage is incomplete")
        db.faq.update_one({"_id": faq["_id"]}, {"$setOnInsert": {
            key: value for key, value in faq.items() if key != "_id"
        }}, upsert=True)
        print(f"Trade Law: 324 entries verified. Added: {result.upserted_count}.", flush=True)
        print(f"Trade Law vectors: {build_index(collection)}.", flush=True)


if __name__ == "__main__":
    main()
