# Chatbot Luật Thương mại Việt Nam

Chatbot chạy trên máy cá nhân. Giao diện gửi câu hỏi tới FastAPI. Backend tra văn bản trong MongoDB theo số điều, từ khóa hoặc vector PhoBERT. Nếu có FAQ phù hợp, Qwen local có thể chọn đoạn luật để đối chiếu. Bot có thể hỏi thêm dữ kiện và gợi ý các bước kiểm tra hồ sơ.

## Cấu trúc dự án

```text
.
├── backend/
│   ├── main.py        # API /chat, /api/health và điều phối câu hỏi
│   ├── search/        # Tra điều luật, FAQ, vector PhoBERT
│   └── services/      # RAG với Qwen, hỏi thêm và gợi ý các bước
├── ui/                # HTML, CSS và JavaScript
├── data/              # Luật, FAQ và ca kiểm thử để nhập MongoDB
├── scripts/           # Chạy local, nhập dữ liệu, lập chỉ mục
├── docs/              # Hướng dẫn vận hành chi tiết
├── requirements.txt   # Phiên bản các thư viện đã dùng
└── Chay Chatbot.cmd   # Mở chatbot trên Windows
```

## Chạy trên máy đã cài

Nhấp đúp `Chay Chatbot.cmd`, hoặc chạy `.venv\Scripts\python.exe -m scripts.run_local` từ thư mục dự án. Mở [giao diện chatbot](http://127.0.0.1:8000/), [Swagger](http://127.0.0.1:8000/docs) hoặc [trạng thái dịch vụ](http://127.0.0.1:8000/api/health).

## Thiết lập trên một máy Windows khác

Dự án đã được chạy với Python 3.14.7. Khởi động MongoDB Server ở `127.0.0.1:27017`, rồi mở Command Prompt (CMD) trong thư mục dự án. Các lệnh sau tạo môi trường riêng, nạp dữ liệu và lập chỉ mục.

```bat
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m scripts.import_seed
.venv\Scripts\python.exe -m scripts.index_phobert --download
.venv\Scripts\python.exe -m scripts.import_full_trade_law
.venv\Scripts\python.exe -m scripts.import_ecommerce_law
.venv\Scripts\python.exe -m scripts.import_ownership_retention
.venv\Scripts\python.exe -m scripts.import_logistics_faq
```

Lần lập chỉ mục đầu cần mạng để tải [PhoBERT](https://huggingface.co/vinai/phobert-base). Chạy theo thứ tự để mô hình sẵn sàng trước khi tạo vector điều luật. Các script nhập chỉ bổ sung bản ghi thiếu hoặc đối chiếu với dữ liệu nguồn tương ứng.

### Bật Qwen local

Tải gói Windows CPU từ [llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases). Giải nén chương trình và các DLL đi kèm sao cho `llama-server.exe` nằm ở `.cache\llama\bin\llama-server.exe`. Tải một bản GGUF tương thích từ [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) và lưu ở `.cache\llama\model.gguf`. Sau đó mở `Chay Chatbot.cmd`. Khi mô hình lên, `/api/health` báo `generator_ready: true`.

Bạn có thể chạy tính năng tra cứu trước khi thiết lập Qwen. Script `scripts/test_jev_openrouter.py` dùng để thử Jev riêng, cần khóa OpenRouter nếu chạy.

## Dữ liệu và kiểm thử

- Luật Thương mại gồm 324 số điều theo bản hợp nhất 113/VBHN-VPQH. Dữ liệu ghi rõ những điều đã bãi bỏ.
- Luật Thương mại điện tử gồm 41 điều của Luật 122/2025/QH15. Kho cũng có căn cứ bổ sung về bảo lưu quyền sở hữu và logistics.
- `data/faq.json` và `data/evaluation_cases.json` là dữ liệu mẫu để dựng lại kho. Lịch sử hội thoại do trình duyệt lưu.
- Thử nhập “Tra cứu Điều 290 Luật Thương mại” để kiểm tra tra theo số điều, rồi thử “Hàng hóa bị mất trong kho của doanh nghiệp logistics, mức bồi thường tính thế nào?” để kiểm tra câu tình huống và hỏi thêm.

Xem thêm [hướng dẫn vận hành](docs/HUONG%20DAN.txt), [văn bản hợp nhất Luật Thương mại](https://vanban.chinhphu.vn/?docid=215232&pageid=27160) và [Luật Thương mại điện tử](https://congbao.chinhphu.vn/van-ban/luat-so-122-2025-qh15-468683.htm).
