import getpass
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL = "typesafe/jev-1.14"
URL = "https://openrouter.ai/api/alpha/decisions"


def call_jev(key: str) -> dict:
    body = {
        "model": MODEL,
        "state": "Công ty tôi nhận hàng trễ. Tôi có yêu cầu phạt được không?",
        "questions": {
            "next_step": {
                "type": "choice",
                "instructions": "Chọn bước xử lý phù hợp cho chatbot phạt vi phạm hợp đồng mua bán hàng hóa.",
                "criteria": {
                    "ask_clarification": "Tình huống cụ thể, chưa rõ có thỏa thuận phạt hay không.",
                    "answer_general": "Câu hỏi về quy định chung, không gắn với tình huống cụ thể.",
                    "out_of_scope": "Câu hỏi không thuộc chủ đề phạt vi phạm hợp đồng mua bán hàng hóa.",
                },
            },
        },
    }
    request = Request(
        URL,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        key = getpass.getpass("Dan API key OpenRouter (an khi nhap): ").strip()
    if not key:
        raise SystemExit("Chua nhap API key.")
    try:
        result = call_jev(key)
        decision = result["answers"]["next_step"]
        print(json.dumps({"model": result["model"], "choice": decision["choice"],
                          "confidence": decision.get("confidence")}, indent=2))
    except HTTPError as exc:
        hints = {401: "Kiem tra API key OpenRouter.", 402: "Kiem tra so du OpenRouter.",
                 429: "Bi gioi han tan suat. Thu lai sau."}
        raise SystemExit(f"OpenRouter HTTP {exc.code}. {hints.get(exc.code, 'Kiem tra trang API cua model.')}") from None
    except (URLError, TimeoutError):
        raise SystemExit("Khong ket noi duoc OpenRouter. Kiem tra Internet va thu lai.") from None
    except (KeyError, TypeError, ValueError):
        raise SystemExit("OpenRouter khong tra ve lua chon nhu mong doi.") from None


if __name__ == "__main__":
    main()
