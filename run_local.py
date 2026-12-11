"""Entrypoint tương thích với Chay Chatbot.cmd và lệnh chạy cũ."""
from scripts.run_local import main


if __name__ == "__main__":
    raise SystemExit(main())
