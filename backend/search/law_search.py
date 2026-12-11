"""Tra trực tiếp văn bản Luật Thương mại theo điều và theo vấn đề."""
import math
import re
import unicodedata

import numpy as np
from pymongo import UpdateOne

from .phobert_search import ENCODER_VERSION, encode
from .vector_passages import recover_passage

LAW = "113/VBHN-VPQH"
ECOM_LAW = "122/2025/QH15"
ECOM_NAME = "Luật Thương mại điện tử"
ECOM_HINT = re.compile(r"122/2025/qh15|thương mại điện tử|tmđt|livestream|tiếp thị liên kết|sàn(?: bán hàng| online| giao dịch trực tuyến)|website bán hàng|(?:bán|đặt) hàng trực tuyến|chứng thực hợp đồng điện tử")
ECOM_NAME_HINT = re.compile(r"122/2025/qh15|luật thương mại điện tử|luật tmđt")
TRADE_NAME_HINT = re.compile(r"36/2005/qh11|113/vbhn-vpqh|luật thương mại(?! điện tử)")
PRE_EFFECTIVE = re.compile(
    r"(?:\bnăm\s+(?:202[0-5]|20[01]\d)\b|\b(?:tháng\s+0?[1-6]\s+năm\s+2026|"
    r"\d{1,2}[/.-]0?[1-6][/.-]2026)\b)"
)
ARTICLE = re.compile(r"\bđiều\s+(\d{1,3})\b", re.I)
GET_ARTICLE = re.compile(r"^(?:(?:tra(?: cứu)?|xem|đọc|nội dung|cho (?:tôi|mình) (?:xem|hỏi))\s+)?(?:khoản\s+\d+\s+)?điều\b")
OTHER_LAW = re.compile(r"\b(?:bộ luật dân sự|luật dân sự|luật doanh nghiệp|luật đất đai|luật hôn nhân|luật thuế)\b")
INDEX = "article_phobert"
STOP = set("có không gì nào như thế sao tôi mình được phải những các của với từ cho một là ra trong theo và khi về bao hỏi luật điều khoản nội dung đúng biết đã chưa bên việc thể còn nếu".split())
EDGES = re.compile(r"(?<=[?;])\s+|\s+và\s+(?=(?:có thể\s+|có\s+|muốn\s+)?(?:yêu cầu|đòi|từ chối|hủy|huỷ|tạm ngừng|đình chỉ|phạt|bồi thường|thanh toán)\b)")
DELIVERY = re.compile(r"giao (?:hàng )?(?:sau|trễ|chậm|muộn|quá hạn|không đúng hạn)|thời hạn giao hàng|hạn giao hàng|giao hàng.*sau hạn")
REFUSAL = re.compile(r"từ chối (?:nhận(?: hàng)?|hàng)|hủy bỏ|huỷ bỏ|h[ủu][yỷ] hợp đồng")
DAMAGES = re.compile(r"bồi thường|đòi (?:tiền )?thiệt hại|đền bù")
PENALTY = re.compile(r"(?:áp |tiền |điều khoản |mức |yêu cầu )phạt|phạt vi phạm")


def _normalize_yes(text):
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(char for char in folded if unicodedata.category(char) != "Mn")


def terms(text):
    words = (word for word in re.findall(r"[^\W_]+", text.casefold()) if word not in STOP)
    return {_normalize_yes(word) for word in words if len(word) > 1}


def article_input(row):
    return row["title"] + ". " + row["text"][:950]


def build_index(collection, law=LAW):
    selector = {"law_number": law} if law == ECOM_LAW else {"consolidation_number": LAW}
    selection = {**selector, "text": {"$type": "string"}}
    pending = list(collection.find({**selection, f"{INDEX}.version": {"$ne": ENCODER_VERSION}},
                                   {"title": 1, "text": 1}))
    if pending:
        vectors = encode([article_input(row) for row in pending])
        collection.bulk_write([
            UpdateOne({"_id": row["_id"], "text": row["text"], "title": row["title"]},
                      {"$set": {INDEX: {"version": ENCODER_VERSION, "vector": vector}}})
            for row, vector in zip(pending, vectors)
        ])
    return collection.count_documents({**selection, f"{INDEX}.version": ENCODER_VERSION})


def article_source(row):
    return {key: row[key] for key in ("article", "title", "source_url", "law_number", "law_name", "effective_from")
            if key in row}


def _answer(issues, matches, method, law_name="Luật Thương mại"):
    ids = list(dict.fromkeys(number for issue in issues for number in issue["articles"]))
    links = [article_source(matches[number]) for number in ids]
    chunks = []
    for issue in issues:
        citation = ", ".join(str(number) for number in issue["articles"])
        label = f"\nCăn cứ: Điều {citation} {law_name}." if citation else ""
        chunks.append(f"{issue['title']}\n{issue['answer']}{label}")
    return {"status": "answer", "answer": "\n\n".join(chunks), "issues": issues, "articles": ids,
            "sources": links, "source_url": links[0]["source_url"], "match_method": method,
            "answer_mode": "extracted"}


def _issue(title, answer, articles):
    return {"title": title, "answer": answer, "articles": articles}


def structured_delivery(collection, question, *, multi_only):
    """Separate common delivery disputes by the remedy sought."""
    if not DELIVERY.search(question):
        return None
    refusal, damages = REFUSAL.search(question), DAMAGES.search(question)
    if multi_only and not refusal and not damages:
        return None
    if not refusal and not damages and PENALTY.search(question):
        return None  # Let the existing penalty FAQ request the agreement first.

    issues = [_issue("Thời hạn giao hàng",
        "Nếu bên bán giao sau thời hạn ghi trong hợp đồng, đó là giao không đúng thời điểm đã thỏa thuận, trừ khi thời hạn đã được gia hạn hoặc có tình tiết làm thay đổi nghĩa vụ. Kiểm tra điều khoản giao hàng, phụ lục và chứng từ giao nhận.",
        [37])]
    if refusal:
        issues.append(_issue("Từ chối nhận hàng hoặc hủy hợp đồng",
            "Giao trễ không tự động cho phép từ chối nhận hàng. Cần kiểm tra hợp đồng có quy định giao trễ là điều kiện hủy hay không, hoặc việc giao trễ có làm bên mua không đạt được mục đích giao kết đến mức là vi phạm cơ bản hay không. Nếu việc giao đúng hạn phục vụ một mục đích cụ thể, cần đối chiếu mục đích đó với hợp đồng và trao đổi giữa hai bên. Cần xét căn cứ miễn trách nhiệm. Nếu áp dụng hủy bỏ, phải thông báo ngay cho bên kia.",
            [56, 3, 294, 312, 315]))
    if damages:
        issues.append(_issue("Yêu cầu bồi thường",
            "Cần chứng minh có vi phạm, có thiệt hại thực tế và giao trễ là nguyên nhân trực tiếp. Có thể xem xét khoản tổn thất thực tế, trực tiếp và khoản lợi trực tiếp bị mất nếu chứng minh được. Nên giữ hợp đồng, chứng từ giao nhận, đơn hàng bị hủy hoặc chứng từ chi phí và tài liệu về biện pháp hạn chế tổn thất. Bồi thường vẫn có thể được xem xét nếu hợp đồng bị hủy, với các điều kiện tương ứng.",
            [302, 303, 304, 305, 314] if refusal else [302, 303, 304, 305, 294]))
    if refusal and "trước tết" in question and "sau tết" in question:
        issues[1]["answer"] += " Trong tình huống này, việc đặt hàng để bán dịp Tết là một dữ kiện cần xem xét, nhưng cần chứng cứ về mục đích giao kết."
    ids = {number for issue in issues for number in issue["articles"]}
    rows = {row["article"]: row for row in collection.find(
        {"consolidation_number": LAW, "article": {"$in": list(ids)}, "text": {"$type": "string"}},
        {"article": 1, "title": 1, "source_url": 1, "law_number": 1, "law_name": 1},
    )}
    return _answer(issues, rows, "multi_issue" if len(issues) > 1 else "direct_law") if ids <= rows.keys() else None


def question_parts(question):
    return [part.strip(" .?!;") for part in EDGES.split(question) if terms(part)][:4]


def direct_law(collection, question, *, law=LAW, explicit=False):
    is_ecom = law == ECOM_LAW
    law_name = ECOM_NAME if is_ecom else "Luật Thương mại"
    selector = {"law_number": ECOM_LAW} if is_ecom else {"consolidation_number": LAW}
    if OTHER_LAW.search(question):
        return None
    numbers = (list(dict.fromkeys(int(value) for value in ARTICLE.findall(question)))[:5]
               if explicit or GET_ARTICLE.match(question) else [])
    query = {**selector, "text": {"$type": "string"}}
    projection = {"article": 1, "title": 1, "text": 1, "source_url": 1, "law_number": 1,
                  "law_name": 1, "effective_from": 1, "article_status": 1}
    if numbers:
        rows = collection.find({**query, "article": {"$in": numbers}}, projection)
        catalog = {row["article"]: row for row in rows}
        findings = [
            _issue(f"Điều {n} · {catalog[n]['title']}", catalog[n]["text"], [n])
            if n in catalog else _issue(f"Điều {n}", f"Điều này chưa có trong kho {law_name} của bot.", [])
            for n in numbers
        ]
        return _answer(findings, catalog, "article", law_name) if catalog else {
            "status": "no_match", "message": f"Điều bạn yêu cầu chưa có trong kho {law_name}."}

    rows = list(collection.find(query, {**projection, INDEX: 1}).sort("article", 1))
    catalog = {row["article"]: row for row in rows}

    parts = question_parts(question)
    if not parts:
        return None
    candidates = rows if is_ecom else [row for row in rows
                                      if row["article"] not in {3, 266} and row.get("article_status") != "repealed"]
    titles = [terms(row["title"]) for row in candidates]
    bodies = [terms(row["text"]) for row in candidates]
    vectors = [row.get(INDEX, {}).get("vector") for row in candidates]
    query_vectors = None
    if candidates and all(vectors):
        try:
            matrix = np.asarray(vectors, dtype=np.float32)
            center = matrix.mean(axis=0)
            matrix -= center
            matrix /= np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-8)
            queries = np.asarray(encode(parts), dtype=np.float32) - center
            queries /= np.maximum(np.linalg.norm(queries, axis=1, keepdims=True), 1e-8)
            query_vectors = queries @ matrix.T
        except (ImportError, OSError, RuntimeError, ValueError):
            pass  # Use exact and keyword search if the encoder is unavailable.

    findings, seen = [], set()
    used_vector_passage = False
    for i, part in enumerate(parts):
        tokens = terms(part)
        weights = {term: math.log(1 + len(bodies) / (1 + sum(term in body for body in bodies))) for term in tokens}
        total = sum(weights.values()) or 1.0
        scores = []
        for j, row in enumerate(candidates):
            hits = tokens & titles[j]
            if len(hits) < 2:
                continue
            title_coverage = sum(weights[t] for t in hits) / total
            specificity = len(hits) / max(len(titles[j]), 1)
            body_coverage = sum(weights[t] for t in tokens & bodies[j]) / total
            lexical = .55 * title_coverage + .3 * specificity + .15 * body_coverage
            semantic = None if query_vectors is None else float(query_vectors[i, j])
            if semantic is not None and semantic < .24 and body_coverage < .42:
                continue
            score = lexical if semantic is None else .82 * lexical + .18 * max(0, semantic)
            scores.append((score, row))
        scores.sort(key=lambda item: item[0], reverse=True)
        if not scores or scores[0][0] < .30 or (len(scores) > 1 and scores[0][0] - scores[1][0] < .04):
            recovered = recover_passage(tokens, titles, bodies, candidates,
                                        None if query_vectors is None else query_vectors[i], weights, terms)
            if recovered:
                row, passage = recovered
                if row["article"] not in seen:
                    findings.append(_issue(f"Điều {row['article']} · {row['title']}",
                                           "Đoạn luật để đối chiếu:\n" + passage, [row["article"]]))
                    seen.add(row["article"])
                    used_vector_passage = True
                continue
            findings.append(_issue("Phần cần làm rõ", f"Chưa đủ căn cứ để trả lời phần: “{part}”.", []))
            continue
        row = scores[0][1]
        if row["article"] not in seen:
            findings.append(_issue(f"Điều {row['article']} · {row['title']}",
                                   "Quy định tham khảo để đối chiếu tình huống:\n" + row["text"], [row["article"]]))
            seen.add(row["article"])
    method = "multi_issue" if len(parts) > 1 else ("vector_law" if used_vector_passage else "direct_law")
    return _answer(findings, catalog, method, law_name) if seen else None





def lookup_by_scope(collection, question):
    named_ecom = bool(ECOM_NAME_HINT.search(question))
    named_trade = bool(TRADE_NAME_HINT.search(question))
    numbers = {int(number) for number in ARTICLE.findall(question)}
    if named_ecom and named_trade:
        return {"status": "clarify", "message": "Bạn đang hỏi về cả hai văn bản. Hãy gửi riêng phần về Luật Thương mại và phần về Luật Thương mại điện tử để mình dẫn đúng điều luật."}
    if named_trade and numbers:
        return direct_law(collection, question, explicit=True)
    if named_ecom or ECOM_HINT.search(question):
        if PRE_EFFECTIVE.search(question):
            return {"status": "no_match", "message": "Luật Thương mại điện tử 122/2025/QH15 có hiệu lực từ 01/07/2026. Câu hỏi về thời điểm trước đó cần căn cứ có hiệu lực tại thời điểm xảy ra sự việc."}
        # The effective date and transition are common searches with short titles.
        if not numbers:
            if re.search(r"chuyển tiếp|chuyển tiêp|đăng ký.*trước|thông báo.*trước", question):
                return direct_law(collection, "điều 41", law=ECOM_LAW, explicit=True)
            if re.search(r"khi nào.*hiệu lực|hiệu lực.*(?:ngày|khi nào)", question):
                return direct_law(collection, "điều 40", law=ECOM_LAW, explicit=True)
        return direct_law(collection, question, law=ECOM_LAW, explicit=bool(numbers)) or {
            "status": "no_match", "message": "Mình chưa tìm được điều phù hợp trong Luật Thương mại điện tử. Bạn có thể nêu rõ vai trò của mình, chủ đề hoặc số điều cần tra cứu."}
    if numbers and GET_ARTICLE.match(question):
        law_numbers = {row["article"] for row in collection.find(
            {"law_number": ECOM_LAW, "article": {"$in": list(numbers)}}, {"article": 1}
        )}
        if len(numbers) == 1 and law_numbers:
            number = next(iter(numbers))
            old = collection.find_one({"consolidation_number": LAW, "article": number}, {"_id": 1})
            if old:
                return {"status": "clarify", "message": f"Điều {number} có trong cả hai văn bản. Bạn muốn tra Điều {number} Luật Thương mại hay Điều {number} Luật Thương mại điện tử?"}
            return direct_law(collection, question, law=ECOM_LAW, explicit=True)
    return None
