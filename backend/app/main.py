import logging
import re
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from .paths import FRONTEND_DIR
from .services.guided_chat import add_guidance, apply_fact, continuation
from .search.law_search import GET_ARTICLE, OTHER_LAW, direct_law, lookup_by_scope, question_parts, structured_delivery
from .search.ownership_retention import lookup_ownership_retention
from .search.phobert_search import confident_match, search_faqs, variants
from .services.rag_service import generate_answer, generator_ready, legal_documents

app = FastAPI(title="Chatbot luật thương mại", version="0.4.0")
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")
client = MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=3000)
db = client["legal_chatbot"]
logger = logging.getLogger(__name__)
FAQ_FILTER = {"status": "seed_demo"}
SCOPE_EXCLUSIONS = re.compile(
    r"\b(hợp đồng lao động|sa thải|trợ cấp thôi việc|dùng cá nhân|bộ luật hình sự|"
    r"hợp đồng xây dựng|pháp luật nước ngoài|đăng ký tạm trú|chỗ ở tạm trú)\b",
    re.I,
)
FUTURE_YEAR = re.compile(r"\b(?:năm\s+|\d{1,2}[/.-]\d{1,2}[/.-])20(?:2[7-9]|[3-9]\d)\b")
YES = {
    "có", "có rồi", "có ghi", "có thỏa thuận", "có thoả thuận", "có điều khoản phạt",
    "có ghi điều khoản phạt", "có ghi thỏa thuận rồi", "hợp đồng có ghi", "hợp đồng có điều khoản phạt",
}
NO = {"không", "không có", "không có điều khoản phạt", "không thỏa thuận", "không thoả thuận", "không ghi"}
UNSURE = {"không rõ", "chưa rõ", "chưa biết", "chưa xem", "chưa xác định", "không nhớ"}


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)
    follow_up: str | None = Field(default=None, max_length=300)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    history: list[Message] = Field(default_factory=list, max_length=12)


def normalize(text: str) -> str:
    return " ".join(text.casefold().split()).rstrip("?.!").strip()


def no_match(message="Mình chưa tìm được căn cứ phù hợp. Bạn có thể nêu rõ loại hợp đồng, hành vi vi phạm hoặc điều luật cần tra cứu."):
    return {"status": "no_match", "message": message}


def clarification(faq, method):
    return {
        "status": "clarify",
        "message": faq["required_facts"][0]["prompt"],
        "faq_id": faq["_id"],
        "match_method": method,
    }


def answer_from_sources(question, faq, method, reference=None):
    reference = reference or faq["answer"]
    documents = legal_documents(db.legal_sources, faq.get("source_ids", []))
    answer, mode = generate_answer(question, reference, documents)
    sources = [document.metadata for document in documents]
    return {
        "status": "answer",
        "faq_id": faq["_id"],
        "answer": answer,
        "articles": [source["article"] for source in sources] or faq["articles"],
        "source_url": sources[0]["source_url"] if sources else faq["source_url"],
        "sources": sources,
        "match_method": method,
        "answer_mode": mode,
    }


def follow_up(request, question, faqs):
    if len(request.history) < 2:
        return None
    previous_user, previous_bot = request.history[-2:]
    if previous_user.role != "user" or previous_bot.role != "assistant":
        return None

    for faq in faqs:
        if not faq["required_facts"]:
            continue
        fact = faq["required_facts"][0]
        if normalize(fact["prompt"]) != normalize(previous_bot.content):
            continue
        if fact["key"] == "penalty_agreement":
            if question in YES:
                return answer_from_sources(
                    previous_user.content + "\nNgười dùng xác nhận hợp đồng có điều khoản phạt.",
                    faq,
                    "follow_up",
                )
            if question in NO:
                related = next((item for item in faqs if item["_id"] == "ltm-faq-khong-thoa-thuan-phat"), None)
                if related:
                    return answer_from_sources(
                        previous_user.content + "\nNgười dùng xác nhận hợp đồng không có điều khoản phạt.",
                        related,
                        "follow_up",
                    )
            if question in UNSURE:
                return {"status": "clarify", "message": fact["prompt"], "faq_id": faq["_id"], "match_method": "follow_up"}
        if fact["key"] == "breached_obligation_value" and (question in YES | NO | UNSURE or re.fullmatch(r"[\d .,'₫đ]+(?:triệu|nghìn|tỷ|đồng)?", question)):
            return answer_from_sources(previous_user.content, faq, "follow_up")
    return None


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/health")
def health():
    try:
        count = db.faq.count_documents(FAQ_FILTER)
    except PyMongoError:
        return {"status": "degraded", "knowledge_count": 0, "generator_ready": False}
    return {"status": "ok", "knowledge_count": count, "generator_ready": generator_ready()}


@app.post("/chat")
def chat(request: ChatRequest):
    prior = continuation(request.history, request.question)
    if prior and not (OTHER_LAW.search(normalize(request.question))
                      or SCOPE_EXCLUSIONS.search(request.question) or FUTURE_YEAR.search(normalize(request.question))):
        original, topic = prior
        # Keep the original wording for known FAQ matches. A generic reply can
        # include the new fact to look for a more specific source in MongoDB.
        result = None
        if topic in {"general", "ecommerce"}:
            result = resolve_chat(ChatRequest(question=(original + " " + request.question)[:500]))
        if not result or result["status"] != "answer":
            result = resolve_chat(ChatRequest(question=original[:500]))
        return add_guidance(apply_fact(result, request.question, topic) if result["status"] == "answer" else result,
                            original, previous_topic=topic)
    return add_guidance(resolve_chat(request), request.question)


def resolve_chat(request: ChatRequest):
    question = normalize(request.question)
    if not question:
        raise HTTPException(status_code=400, detail="Bạn hãy nhập câu hỏi.")
    if FUTURE_YEAR.search(question):
        return no_match("Kho này chưa tra cứu được quy định áp dụng từ năm 2027. Với Luật Thương mại, hãy kiểm tra Luật 27/2026/QH16, mốc hiệu lực của từng quy định và thời điểm giao kết.")

    try:
        if not SCOPE_EXCLUSIONS.search(question):
            if result := lookup_ownership_retention(db.legal_sources, question):
                return result
        if OTHER_LAW.search(question):
            return no_match("Kho hỗ trợ Luật Thương mại, Luật Thương mại điện tử và phần bảo lưu quyền sở hữu của Bộ luật Dân sự.")
        if result := lookup_by_scope(db.legal_sources, question):
            return result
        if SCOPE_EXCLUSIONS.search(question):
            return no_match("Kho hiện hỗ trợ Luật Thương mại và Luật Thương mại điện tử.")
        faqs = list(db.faq.find(FAQ_FILTER, {"phobert": 0}))
        if result := follow_up(request, question, faqs):
            return result

        for faq in faqs:
            if any(question == normalize(example) for example in variants(faq)):
                if faq["required_facts"]:
                    return clarification(faq, "exact")
                return answer_from_sources(request.question, faq, "exact")

        if GET_ARTICLE.match(question):
            if result := direct_law(db.legal_sources, question):
                return result
        if result := structured_delivery(db.legal_sources, question, multi_only=True):
            return result

        if len(question_parts(question)) > 1:
            if result := direct_law(db.legal_sources, question):
                return result

        if len(question_parts(question)) == 1:
            words = " " + " ".join(re.findall(r"[^\W_]+", question)) + " "
            topic_matches = [
                faq for faq in faqs
                if any(f" {phrase} " in words for phrase in faq.get("match_phrases", []))
                and (not (required := faq.get("match_required_phrases"))
                     or any(f" {phrase} " in words for phrase in required))
            ]
            if len(topic_matches) == 1:
                faq = topic_matches[0]
                if faq["required_facts"]:
                    return clarification(faq, "phrase")
                return answer_from_sources(request.question, faq, "phrase")

        try:
            matches = search_faqs(db.faq, request.question)
        except (ImportError, OSError, RuntimeError):
            logger.exception("Không chạy được bộ tìm kiếm PhoBERT")
            matches = []
        if faq := confident_match(matches):
            if faq["required_facts"]:
                return clarification(faq, "phobert")
            return answer_from_sources(request.question, faq, "phobert")
        if result := structured_delivery(db.legal_sources, question, multi_only=False):
            return result
        if result := direct_law(db.legal_sources, question):
            return result
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="Chưa kết nối được MongoDB.") from error

    return no_match()


