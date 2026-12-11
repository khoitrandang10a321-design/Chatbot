"""Seed the reviewed warehouse loss FAQ and its supplementary decree source."""
from pymongo import MongoClient


DECREE = {
    "_id": "nd-163-2017-art-5",
    "law_number": "163/2017/NĐ-CP",
    "law_name": "Nghị định 163/2017/NĐ-CP",
    "title": "Giới hạn trách nhiệm · Nghị định 163/2017/NĐ-CP",
    "article": 5,
    "content_type": "reviewed_article_summary",
    "effective_from": "2018-02-20",
    "source_url": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2018/01/163.signed.pdf#page=4",
    "text": (
        "Áp dụng giới hạn theo pháp luật liên quan nếu có. Nếu pháp luật liên quan không quy định, "
        "áp dụng thỏa thuận. Nếu cũng không có thỏa thuận, mức tối đa là 500 triệu đồng mỗi yêu cầu "
        "khi khách hàng chưa báo trước trị giá. Nếu đã báo trước và doanh nghiệp logistics xác nhận, "
        "giới hạn không vượt quá trị giá đó. Khi nhiều công đoạn có các giới hạn khác nhau, "
        "dùng giới hạn của công đoạn có hạn mức cao nhất."
    ),
}

FAQ = {
    "_id": "ltm-faq-mat-hang-logistics",
    "status": "seed_demo",
    "topic": "mat_hang_logistics",
    "scope": "dich_vu_logistics",
    "question": "Hàng bị mất trong kho logistics thì bồi thường thế nào?",
    "paraphrases": [],
    "match_phrases": [
        "logistics", "lô gi stíc", "lô gi stic", "dịch vụ lưu kho", "dịch vụ kho bãi",
        "kho thuê", "bên giữ kho", "đơn vị kho bãi", "gửi hàng vào kho", "đơn vị lưu kho",
    ],
    "match_required_phrases": [
        "bị mất", "mất hàng", "mất hàng hóa", "mất hàng hoá", "thất lạc", "mất mát",
        "thiếu hàng", "bồi thường", "đền bù",
    ],
    "required_facts": [],
    "answer": (
        "Khi nào phải bồi thường? Nếu doanh nghiệp đã nhận hàng để lưu kho, vi phạm nghĩa vụ "
        "theo hợp đồng và vi phạm đó trực tiếp gây tổn thất thực tế, doanh nghiệp có thể phải "
        "bồi thường. Cần đối chiếu các căn cứ miễn trách, như lỗi của khách hàng, làm đúng chỉ dẫn "
        "của khách hàng hoặc khuyết tật của hàng hóa (Điều 237, 294 và 303 Luật Thương mại).\n\n"
        "Tính mức bồi thường thế nào? Trước hết xác định phần tổn thất có thể chứng minh và "
        "đối chiếu quy định riêng về logistics. Nếu có giới hạn theo pháp luật liên quan thì "
        "áp dụng quy định đó. Nếu không có, xem mức đã thỏa thuận. Khi cả hai đều không có, "
        "mức trần là 500 triệu đồng cho mỗi yêu cầu nếu khách chưa báo trước trị giá. Nếu đã "
        "báo trước và được xác nhận, mức trần không vượt quá trị giá đã xác nhận. Đây là giới hạn, "
        "không phải số tiền mặc định được nhận. Doanh nghiệp không được hưởng giới hạn nếu có "
        "chứng cứ đáp ứng điều kiện về hành vi cố ý hoặc mạo hiểm tại khoản 3 Điều 238 Luật Thương mại "
        "(Điều 302–304 Luật Thương mại và Điều 5 Nghị định 163/2017/NĐ-CP).\n\n"
        "Nếu đã giao hàng, cần kiểm tra ngay các mốc thông báo khiếu nại trong 14 ngày và "
        "thông báo về việc bị kiện trong 9 tháng kể từ ngày giao theo điểm đ, e khoản 1 Điều 237. "
        "Nếu hàng mất toàn bộ và chưa giao, hãy xác minh mốc áp dụng theo hồ sơ cụ thể."
    ),
    "articles": [237, 238, 5, 294, 302, 303, 304],
    "source_ids": ["ltm-113-art-237", "ltm-113-art-238", DECREE["_id"],
                   "ltm-113-art-294", "ltm-113-art-302", "ltm-113-art-303", "ltm-113-art-304"],
    "source_url": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/9/113-vbhn-vpqh.pdf#page=59",
}


def main():
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=4000) as client:
        db = client.legal_chatbot
        for collection, record in ((db.legal_sources, DECREE), (db.faq, FAQ)):
            collection.update_one({"_id": record["_id"]}, {"$setOnInsert": {
                key: value for key, value in record.items() if key != "_id"
            }}, upsert=True)
        if db.legal_sources.count_documents({"_id": {"$in": FAQ["source_ids"]}}) != len(FAQ["source_ids"]):
            raise RuntimeError("Missing source for warehouse loss FAQ.")
    print("Logistics FAQ and seven legal sources verified.")


if __name__ == "__main__":
    main()
