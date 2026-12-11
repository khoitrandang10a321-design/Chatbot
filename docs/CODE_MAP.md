# Bản đồ mã nguồn

Tài liệu này giúp tìm đúng file khi đọc bài nộp hoặc sửa chatbot.

## Muốn sửa gì thì mở ở đâu?

| Việc cần làm | Mở file | Kiểm tra lại |
| --- | --- | --- |
| Đổi màu, bố cục hoặc nhãn | [index.html](../frontend/index.html), [styles.css](../frontend/styles.css) | Tải lại trang chat. Thử ở cửa sổ rộng và hẹp. |
| Đổi cách gửi câu hỏi hoặc hiện nguồn | [app.js](../frontend/app.js) | Thử câu hỏi mới và một lượt hội thoại nối tiếp. |
| Sửa dữ liệu đầu vào hoặc thứ tự tìm kiếm | [main.py](../backend/app/main.py) | Gửi cùng câu qua Swagger và kiểm tra JSON trả về. |
| Cải thiện tra cứu theo điều hoặc nội dung | [law_search.py](../backend/app/search/law_search.py), [vector_passages.py](../backend/app/search/vector_passages.py) | Thử tra Điều 290 và một câu diễn đạt tự nhiên. |
| Đổi cách mã hóa hoặc tìm FAQ | [phobert_search.py](../backend/app/search/phobert_search.py), [index_phobert.py](../scripts/index_phobert.py) | Tạo lại vector FAQ nếu thay câu hỏi hoặc cách diễn đạt. |
| Đổi cách Qwen chọn đoạn luật | [rag_service.py](../backend/app/services/rag_service.py) | Kiểm tra căn cứ trích ra khớp nội dung nguồn. |
| Đổi câu hỏi bổ sung hoặc hướng dẫn theo tình huống | [guided_chat.py](../backend/app/services/guided_chat.py) | Thử hai lượt trong cùng một cuộc trò chuyện. |
| Thêm hoặc cập nhật kho | [data/](../data/), [scripts/](../scripts/) | Đối chiếu văn bản chính thức, nhập đúng bộ và kiểm tra lại câu mẫu. |
| Thay đổi cách khởi động local | [run_local.py](../scripts/run_local.py) | Mở launcher và kiểm tra `/api/health`. |

## Theo dõi một lượt chat

1. `frontend/app.js` gom câu hỏi và các lượt gần nhất rồi gửi `POST /chat`.
2. `backend/app/main.py` kiểm tra đầu vào và chọn cách xử lý. Tra theo số điều có thể đi thẳng đến MongoDB. Với câu hỏi tự nhiên, backend xét FAQ, từ khóa và vector tùy tình huống.
3. `backend/app/search/` đọc nguồn luật và tìm đoạn liên quan. Nếu dùng nhánh FAQ có căn cứ, `rag_service.py` có thể gọi Qwen local để chọn trích đoạn.
4. `guided_chat.py` bổ sung bước tiếp theo hoặc câu hỏi làm rõ khi phù hợp. Giao diện hiển thị nội dung cùng liên kết văn bản.

Các điểm chạy cũ `main.py` và `run_local.py` ở thư mục gốc dẫn tới mã trong các thư mục mới.
