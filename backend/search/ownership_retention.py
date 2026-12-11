"""Tra cứu phần bảo lưu quyền sở hữu của Bộ luật Dân sự."""

import re

from .law_search import ARTICLE, ECOM_NAME_HINT, OTHER_LAW, TRADE_NAME_HINT, article_source

CIVIL_LAW = "91/2015/QH13"
TOPIC = re.compile(r"\b(?:bảo lưu|giữ|giữ lại) quyền sở hữu\b")
CIVIL_NAME = re.compile(r"\b(?:bộ luật dân sự|luật dân sự|blds|blđs|91/2015/qh13)\b")
INSTALLMENTS = re.compile(r"\b(?:trả góp|trả chậm|trả dần)\b")
RETURN_GOODS = re.compile(r"\b(?:đòi lại|lấy lại|thu hồi|nhận lại)\s+(?:hàng|tài sản|xe|máy|thiết bị)\b")
ARTICLES = (331, 332, 333, 334, 453)


def lookup_ownership_retention(collection, question):
    if ECOM_NAME_HINT.search(question) or OTHER_LAW.search(CIVIL_NAME.sub("", question)):
        return None
    numbers = tuple(dict.fromkeys(int(n) for n in ARTICLE.findall(question)))
    if numbers and (TRADE_NAME_HINT.search(question) or not set(numbers) <= set(ARTICLES)):
        return None
    if numbers and (CIVIL_NAME.search(question) or TOPIC.search(question)):
        selected = numbers
    elif TOPIC.search(question) or (INSTALLMENTS.search(question) and RETURN_GOODS.search(question)):
        selected = (331, 332, 334) + ((453,) if INSTALLMENTS.search(question) else ())
    else:
        return None

    rows = {row["article"]: row for row in collection.find({
        "law_number": CIVIL_LAW,
        "article": {"$in": list(selected)},
        "content_type": "reviewed_article_summary",
    })}
    if any(number not in rows for number in selected):
        return {"status": "no_match", "message": "Kho đang thiếu bản ghi căn cứ về bảo lưu quyền sở hữu. Bạn có thể đối chiếu Điều 331–334 Bộ luật Dân sự 2015."}

    documents = [rows[number] for number in selected]
    sections = [f"Điều {row['article']} — {row['title']}\n{row['text']}" for row in documents]
    if not numbers:
        sections.append(
            "Với tình huống đã nhận hàng, cần kiểm tra hạn trả tiền và nội dung điều khoản. "
            "Nếu người mua vẫn còn trong hạn thì việc chưa trả tiền chưa đủ để kết luận họ vi phạm. "
            "Quyền yêu cầu trả lại hàng không đồng nghĩa với quyền tự ý cưỡng chế lấy hàng."
        )
    return {
        "status": "answer",
        "answer": "Tóm tắt căn cứ từ Bộ luật Dân sự 2015\n\n" + "\n\n".join(sections),
        "articles": list(selected),
        "sources": [article_source(row) for row in documents],
        "source_url": documents[0]["source_url"],
        "match_method": "direct_law",
        "answer_mode": "extracted",
    }
