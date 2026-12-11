# Chatbot tra cứu Luật Thương mại Việt Nam

Ứng dụng web để **đặt câu hỏi bằng tiếng Việt và tra cứu điều luật có dẫn nguồn**. Bạn có thể hỏi theo số điều hoặc mô tả một tình huống, chẳng hạn giao hàng trễ, mất hàng trong kho logistics hay nhượng quyền lại. Với các tình huống được hỗ trợ, bot còn hỏi thêm dữ kiện và gợi ý giấy tờ hoặc điều khoản cần kiểm tra.

Dự án kết hợp **FastAPI**, **MongoDB**, **PhoBERT** và **Qwen local**. Ứng dụng chạy trên máy cá nhân, với giao diện chat và trang Swagger để thử API.

[Thử nhanh](#thử-nhanh) · [Hệ thống hoạt động thế nào](#hệ-thống-hoạt-động-thế-nào) · [Cài trên máy khác](#cài-trên-máy-windows-khác) · [Cấu trúc mã nguồn](#cấu-trúc-mã-nguồn)

## Cấu trúc dự án

```text
Chatbot/
├── backend/
│   └── app/
│       ├── main.py       # FastAPI và các endpoint
│       ├── paths.py      # Đường dẫn dữ liệu, giao diện và mô hình
│       ├── search/       # Tra điều luật, FAQ và vector PhoBERT
│       └── services/     # Qwen local và xử lý hội thoại
├── frontend/            # Giao diện HTML, CSS và JavaScript
├── data/                # Văn bản pháp luật, FAQ, ca kiểm thử
├── docs/                # Bản đồ mã nguồn và hướng dẫn sử dụng
├── scripts/             # Khởi động, nhập dữ liệu, tạo vector
├── requirements.txt     # Thư viện Python
├── Chay Chatbot.cmd     # Launcher Windows
└── README.md
```

Xem [bản đồ mã nguồn](docs/CODE_MAP.md) để biết file nào cần mở khi muốn sửa giao diện, tìm kiếm hoặc câu hỏi bổ sung.

## Tính năng chính

- Tra cứu theo số điều hoặc hỏi bằng tình huống tiếng Việt.
- Hiển thị câu trả lời, trích đoạn và liên kết văn bản để đối chiếu.
- Gợi ý chứng từ cần kiểm tra và tiếp nhận dữ kiện bổ sung trong cùng cuộc trò chuyện.
- Chạy trên Windows với FastAPI, MongoDB và mô hình local.

## Thử nhanh

Trên máy đã thiết lập, mở [Chay Chatbot.cmd](Chay%20Chatbot.cmd) rồi truy cập [giao diện chat](http://127.0.0.1:8000/). Nếu mới tải dự án, làm theo mục [cài đặt](#cài-trên-máy-windows-khác) trước.

| Câu hỏi gợi ý | Bạn có thể xem gì? |
| --- | --- |
| “Tra cứu Điều 290 Luật Thương mại.” | Toàn văn điều luật và liên kết mở nguồn. |
| “Bên nhận quyền có được nhượng quyền lại nếu bên nhượng quyền chưa đồng ý không?” | Câu trả lời có căn cứ và câu hỏi tiếp về sự chấp thuận trong hợp đồng hoặc văn bản riêng. |
| “Hàng hóa bị mất trong kho logistics thì khi nào doanh nghiệp phải bồi thường?” | Điều kiện cần đối chiếu, hướng dẫn giữ chứng từ và câu hỏi bổ sung về hợp đồng, trị giá hàng. |
| “Công ty giao hàng sau Tết dù hợp đồng yêu cầu giao trước Tết. Tôi có thể từ chối nhận và yêu cầu bồi thường không?” | Câu trả lời chia theo từng vấn đề như thời hạn giao, từ chối nhận hàng và bồi thường. |

Bạn có thể trả lời câu hỏi bổ sung ngay trong cùng cuộc trò chuyện. Chẳng hạn, sau khi bot hỏi về hợp đồng nhượng quyền, nhập “Bên nhượng quyền chưa đồng ý” để bot đối chiếu thêm dữ kiện.

## Hệ thống hoạt động thế nào

```mermaid
flowchart LR
    UI["Giao diện chat"] --> API["FastAPI · POST /chat"]
    API --> Search["Tìm theo số điều, từ khóa hoặc vector"]
    Search <--> Mongo[("MongoDB · Văn bản, FAQ và vector")]
    Search -. "Mã hóa câu hỏi khi cần" .-> PhoBERT["PhoBERT"]
    Search --> Reply["Câu trả lời và nguồn để đối chiếu"]
    Search -. "Nhánh FAQ có căn cứ" .-> Qwen["Qwen local · Chọn đoạn luật"]
    Qwen --> Reply
    Reply --> UI
```

| Thành phần | Vai trò trong dự án |
| --- | --- |
| **FastAPI** | Nhận câu hỏi và lịch sử, điều phối tìm kiếm, trả về câu trả lời cùng nguồn và gợi ý tiếp theo. |
| **MongoDB** | Lưu nội dung điều luật, FAQ, vector đã tạo và dữ liệu kiểm thử. |
| **PhoBERT** | Mã hóa câu hỏi tiếng Việt thành vector. Backend dùng vector cùng từ khóa để xếp hạng nội dung liên quan. |
| **LangChain và Qwen** | Chuẩn bị ngữ cảnh cho mô hình local. Ở nhánh FAQ, Qwen có thể chọn đoạn luật để người dùng kiểm tra phần trả lời đã soạn. |
| **HTML, CSS và JavaScript** | Hiển thị phản hồi, liên kết căn cứ và bước tiếp theo. Lịch sử cuộc trò chuyện được lưu trong trình duyệt. |

## Dữ liệu và phạm vi

| Bộ dữ liệu | Nội dung |
| --- | --- |
| Luật Thương mại | 324 số điều theo Văn bản hợp nhất 113/VBHN-VPQH, có ghi nhận những điều đã bị bãi bỏ. |
| Luật Thương mại điện tử | 41 điều của Luật 122/2025/QH15. |
| Căn cứ bổ sung | Một số quy định về bảo lưu quyền sở hữu và giới hạn trách nhiệm logistics. |
| Hỏi đáp và kiểm thử | 18 FAQ mẫu và 12 tình huống đánh giá để kiểm tra cách bot nhận diện câu hỏi. |

Mỗi căn cứ có liên kết nguồn để đối chiếu. Khi dữ kiện chưa đủ hoặc câu hỏi nằm ngoài kho, bot có thể hỏi thêm hoặc báo chưa tìm thấy căn cứ. Khi áp dụng vào việc thực tế, hãy đối chiếu văn bản gốc, ngày hiệu lực và hồ sơ của mình.

Nguồn chính: [Văn bản hợp nhất Luật Thương mại](https://vanban.chinhphu.vn/?docid=215232&pageid=27160) · [Luật Thương mại điện tử](https://congbao.chinhphu.vn/van-ban/luat-so-122-2025-qh15-468683.htm).

## Cài trên máy Windows khác

### 1. Chuẩn bị môi trường

Tải hoặc clone repo, cài **Python 3.14** và khởi động **MongoDB Server** tại `127.0.0.1:27017`. Dự án đã chạy trên Python 3.14.7. Mở **Command Prompt (CMD)** tại thư mục dự án, nơi có `requirements.txt`.

```bat
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Nạp dữ liệu và lập chỉ mục

Chạy từng dòng theo thứ tự. Lần tải [PhoBERT](https://huggingface.co/vinai/phobert-base) đầu tiên cần kết nối mạng.

```bat
.venv\Scripts\python.exe -m scripts.import_seed
.venv\Scripts\python.exe -m scripts.index_phobert --download
.venv\Scripts\python.exe -m scripts.import_full_trade_law
.venv\Scripts\python.exe -m scripts.import_ecommerce_law
.venv\Scripts\python.exe -m scripts.import_ownership_retention
.venv\Scripts\python.exe -m scripts.import_logistics_faq
```

### 3. Mở chatbot

Nhấp đúp `Chay Chatbot.cmd` hoặc chạy:

```bat
.venv\Scripts\python.exe -m scripts.run_local
```

| Địa chỉ local | Dùng để |
| --- | --- |
| [127.0.0.1:8000](http://127.0.0.1:8000/) | Mở giao diện chat |
| [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Thử `POST /chat` trên Swagger |
| [127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) | Kiểm tra kết nối kho dữ liệu và trạng thái Qwen |

<details>
<summary>Bật Qwen local để chọn trích đoạn luật</summary>

1. Tải bản Windows CPU từ [llama.cpp Releases](https://github.com/ggml-org/llama.cpp/releases). Giải nén chương trình và các DLL đi kèm sao cho có file `.cache\llama\bin\llama-server.exe`.
2. Lưu tệp mô hình GGUF từ [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) tại `.cache\llama\model.gguf`.
3. Mở lại launcher và kiểm tra `generator_ready: true` tại `/api/health`. Bạn có thể dùng chức năng tra cứu khi chưa cài Qwen.

</details>

## Cấu trúc mã nguồn

| Vị trí | Mở khi muốn tìm hiểu hoặc sửa |
| --- | --- |
| [`frontend/`](frontend/) | Bố cục, cách gửi câu hỏi, hiển thị nguồn và lưu lịch sử. |
| [`backend/app/main.py`](backend/app/main.py) | Các route FastAPI, kiểm tra đầu vào và thứ tự xử lý câu hỏi. |
| [`backend/app/search/`](backend/app/search/) | Tra số điều, tìm theo nội dung và vector PhoBERT. |
| [`backend/app/services/`](backend/app/services/) | Gọi Qwen, hỏi thêm và viết hướng dẫn theo chủ đề. |
| [`data/`](data/) | JSON chứa văn bản, FAQ và tình huống đánh giá. |
| [`scripts/`](scripts/) | Lệnh chạy local, nhập MongoDB và tạo vector. |
| [`docs/`](docs/) | Hướng dẫn vận hành bằng CMD hoặc PowerShell. |

Để thử API riêng, gửi JSON `{"question":"Tra cứu Điều 290 Luật Thương mại","history":[]}` đến `POST /chat`. Kết quả có thể chứa `answer`, `sources`, `follow_up` và `next_steps` tùy loại câu hỏi.

Xem [hướng dẫn vận hành chi tiết](docs/HUONG%20DAN.txt) khi cần kiểm tra môi trường Python hoặc cập nhật dữ liệu.
