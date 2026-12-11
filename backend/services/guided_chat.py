"""Hỏi dữ kiện còn thiếu và hướng dẫn đối chiếu các căn cứ đã tìm được."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Guidance:
    prompt: str
    steps: tuple[str, ...]
    fact_pattern: str


GUIDANCE = {
    "delivery": Guidance(
        "Bạn có thể cho biết hạn giao ghi trong hợp đồng, ngày giao thực tế hoặc bên bán có báo lý do giao trễ không?",
        ("Đối chiếu hợp đồng và phụ lục về thời hạn giao với biên bản giao nhận.",
         "Lưu thông báo giao trễ và chứng từ thiệt hại nếu định yêu cầu bồi thường. Kiểm tra điều kiện và cách thông báo trước khi chọn biện pháp xử lý."),
        r"\b(?:hạn giao|giao ngày|giao hôm|giao thực tế|trước tết|sau tết|gia hạn|bất khả kháng|giao trễ|giao chậm|báo trước)\b",
    ),
    "brokerage": Guidance(
        "Hợp đồng môi giới ghi trả thù lao khi giới thiệu được khách hay khi hai bên đã ký hợp đồng?",
        ("Đọc điều khoản về thời điểm phát sinh thù lao và chứng từ cần nộp.",
         "Kiểm tra riêng điều khoản và chứng từ của các chi phí môi giới đã phát sinh."),
        r"\b(?:ký|giới thiệu|thù lao|chi phí|thỏa thuận|thoả thuận|trả tiền|thanh toán|im lặng)\b",
    ),
    "franchise": Guidance(
        "Hợp đồng hoặc văn bản riêng có ghi bên nhượng quyền chấp thuận cho bạn nhượng quyền lại không?",
        ("Kiểm tra điều khoản về nhượng quyền lại và phạm vi chấp thuận.",
         "Lưu văn bản trao đổi hoặc đề nghị bên nhượng quyền xác nhận trước khi cam kết với bên thứ ba."),
        r"\b(?:chấp thuận|đồng ý|văn bản|hợp đồng ghi|không ghi|chưa xin|im lặng)\b",
    ),
    "retention": Guidance(
        "Hạn thanh toán đã qua chưa, và hai bên có ghi điều khoản bảo lưu quyền sở hữu trong hợp đồng hoặc văn bản riêng không?",
        ("Đối chiếu hạn thanh toán, số tiền đã trả và điều khoản bảo lưu.",
         "Lưu chứng từ giao nhận, thanh toán và trao đổi với bên mua trước khi yêu cầu xử lý tài sản."),
        r"\b(?:đến hạn|quá hạn|vẫn còn hạn|hợp đồng ghi|điều khoản|thanh toán|đã trả|chưa trả)\b",
    ),
    "logistics": Guidance(
        "Hợp đồng có ghi mức giới hạn bồi thường không, và bạn có báo trước trị giá lô hàng để đơn vị kho xác nhận không?",
        ("Giữ hợp đồng, phiếu nhập kho, chứng từ trị giá và biên bản kiểm kê. Đề nghị đơn vị kho xác nhận số lượng mất và thời điểm phát hiện.",
         "Gửi khiếu nại bằng văn bản sớm, lưu bằng chứng bên kia đã nhận và kiểm tra mốc tính thời hạn theo tình trạng giao hàng."),
        r"\b(?:trị giá|giá trị|báo trước|khai giá|xác nhận|thỏa thuận|thoả thuận|giới hạn|mức trần)\b",
    ),
    "ecommerce": Guidance(
        "Bạn là người bán, người mua hay đơn vị vận hành nền tảng, và sự việc xảy ra vào thời điểm nào?",
        ("Xác định vai trò của mình và ngày xảy ra sự việc để đối chiếu đúng quy định.",
         "Lưu thông tin giao dịch, thông báo từ nền tảng và nội dung trao đổi liên quan."),
        r"\b(?:người bán|người mua|vận hành|nền tảng|ngày|tháng|livestream|chủ sàn)\b",
    ),
    "general": Guidance(
        "Bạn đang ở vai trò nào trong giao dịch, và điều khoản hoặc sự việc nào bạn muốn đối chiếu với căn cứ trên?",
        ("Xác định ngày xảy ra sự việc và vai trò của từng bên.",
         "Đối chiếu điều được dẫn với hợp đồng, phụ lục và tài liệu trao đổi để xác định dữ kiện nào còn thiếu."),
        r"\b(?:tôi là|bên tôi là|hợp đồng ghi|hợp đồng có|chúng tôi đã|công ty tôi|xảy ra ngày|sự việc)\b",
    ),
}

SHORT_FACT = re.compile(r"^(?:có|không|chưa rõ|không rõ|chưa biết|chưa|không có|có ghi|đã quá hạn)$")


def guidance_for(result, question):
    laws = {source.get("law_number") for source in result.get("sources", [])}
    articles = set(result.get("articles", []))
    if laws == {"122/2025/QH15"}:
        return "ecommerce"
    if laws == {"91/2015/QH13"}:
        return "retention"
    if {237, 238} <= articles and "163/2017/NĐ-CP" in laws:
        return "logistics"
    if {289, 290} & articles:
        return "franchise"
    if {153, 154} & articles:
        return "brokerage"
    if 37 in articles or re.search(r"giao (?:hàng )?(?:sau|trễ|chậm|muộn|quá hạn)", question, re.I):
        return "delivery"
    return "general"


def continuation(history, question):
    if len(history) < 2 or len(question) > 240 or "?" in question:
        return None
    user, assistant = history[-2:]
    if user.role != "user" or assistant.role != "assistant":
        return None
    normalized = question.casefold().strip(" .!")
    for key, guide in GUIDANCE.items():
        if assistant.follow_up == guide.prompt and (
            SHORT_FACT.fullmatch(normalized) or re.search(guide.fact_pattern, normalized)
        ):
            return user.content, key
    return None


def add_guidance(result, question, *, previous_topic=None):
    if result["status"] != "answer" or not result.get("sources") or result.get("match_method") == "article":
        return result
    key = previous_topic or guidance_for(result, question)
    guide = GUIDANCE[key]
    return {**result, "next_steps": list(guide.steps), "follow_up": "" if previous_topic else guide.prompt}


def apply_fact(result, question, topic):
    """Apply an explicit user-provided fact without assuming other conditions."""
    fact = question.casefold()
    note = ""
    if topic == "brokerage" and "giới thiệu" in fact and re.search(r"trả|thanh toán|thù lao", fact):
        note = ("Nếu hợp đồng quy định trả thù lao khi giới thiệu được khách, hãy đối chiếu xem "
                "việc giới thiệu đã đáp ứng đúng điều kiện và mốc thanh toán ghi trong hợp đồng chưa.")
    elif topic == "franchise" and re.search(r"^(?:chưa|không)$|\b(?:chưa|không)(?: có)?(?: được)? (?:đồng ý|chấp thuận)", fact):
        note = ("Nếu bạn xác nhận bên nhượng quyền chưa chấp thuận, hiện chưa đủ điều kiện "
                "để nhượng quyền lại theo khoản 1 Điều 290.")
    elif topic == "retention" and re.search(r"\b(?:chưa đến hạn|vẫn còn hạn)\b", fact):
        note = ("Nếu vẫn còn trong hạn trả tiền, riêng việc chưa thanh toán tại thời điểm này "
                "chưa đủ để kết luận bên mua vi phạm nghĩa vụ thanh toán.")
    elif topic == "logistics" and re.search(r"\b(?:chưa|không) (?:có )?(?:báo trước|khai giá|thông báo trước)", fact):
        note = ("Bạn cho biết chưa báo trước trị giá. Nếu pháp luật liên quan không có mức riêng, "
                "hợp đồng không thỏa thuận và doanh nghiệp vẫn được hưởng giới hạn trách nhiệm, "
                "mức trần cần đối chiếu là 500 triệu đồng cho mỗi yêu cầu bồi thường.")
    if note:
        return {**result, "answer": "Đối chiếu dữ kiện bạn vừa bổ sung\n" + note + "\n\n" + result["answer"]}
    return result
