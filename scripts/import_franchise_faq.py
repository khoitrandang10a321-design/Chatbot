"""Lưu câu trả lời đã đối chiếu về nhượng quyền lại cùng hai nguồn luật."""
from pymongo import MongoClient


FAQ = {
    "_id": "ltm-faq-nhuong-quyen-lai",
    "status": "seed_demo",
    "topic": "nhuong_quyen_lai",
    "scope": "nhuong_quyen_thuong_mai",
    "question": "Nhượng quyền lại cho bên thứ ba cần điều kiện gì?",
    "paraphrases": [],
    "match_phrases": [
        "nhượng quyền lại",
        "nhượng quyền thương mại lại",
        "nhượng lại quyền thương mại",
        "cấp quyền thương mại lại",
        "cấp lại quyền thương mại",
    ],
    "required_facts": [],
    "answer": (
        "Bên nhận quyền chỉ được nhượng quyền lại cho bên thứ ba khi bên nhượng quyền chấp thuận. "
        "Nếu chưa có sự chấp thuận thì chưa được nhượng quyền lại. Căn cứ là khoản 1 Điều 290 "
        "và khoản 7 Điều 289 Luật Thương mại. Bạn có thể kiểm tra hợp đồng và các văn bản liên quan "
        "để xác định việc chấp thuận và phạm vi được phép nhượng quyền lại."
    ),
    "articles": [290, 289],
    "source_ids": ["ltm-113-art-290", "ltm-113-art-289"],
    "source_url": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/9/113-vbhn-vpqh.pdf#page=73",
}


def main():
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        db = client.legal_chatbot
        if db.legal_sources.count_documents({"_id": {"$in": FAQ["source_ids"]}, "text": {"$type": "string"}}) != 2:
            raise RuntimeError("Thiếu Điều 289 hoặc Điều 290 trong MongoDB.")
        db.faq.update_one({"_id": FAQ["_id"]}, {"$setOnInsert": {
            key: value for key, value in FAQ.items() if key != "_id"
        }}, upsert=True)
        print("Verified franchising FAQ and both source articles.")


if __name__ == "__main__":
    main()
