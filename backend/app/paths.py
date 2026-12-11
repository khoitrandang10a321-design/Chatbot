"""Các đường dẫn cố định theo thư mục gốc của dự án."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
CACHE_DIR = ROOT / ".cache"
FRONTEND_DIR = ROOT / "frontend"
