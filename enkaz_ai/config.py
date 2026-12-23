import os
from pathlib import Path

from dotenv import load_dotenv

PROJE_KOKU = Path(__file__).resolve().parent.parent
load_dotenv(PROJE_KOKU / ".env")

VERI_KLASORU = PROJE_KOKU / "data"
ORNEK_VERI = VERI_KLASORU / "ornek_mesajlar.csv"
VERITABANI = VERI_KLASORU / "enkaz_ai.db"

LLM_SAGLAYICI = os.getenv("LLM_SAGLAYICI", "kural").lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
SICAKLIK = 0
RAG_AKTIF = os.getenv("RAG", "1") == "1"
ONLINE_GEOCODING = os.getenv("ONLINE_GEOCODING", "0") == "1"

IHTIYAC_TURLERI = ["arama-kurtarma", "gıda-su", "barınma", "sağlık"]

ACILIYET_RENKLERI = {
    5: "red",
    4: "orange",
    3: "beige",
    2: "blue",
    1: "green",
}
