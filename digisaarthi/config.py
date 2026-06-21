"""Central configuration for DigiSaarthi.

Everything is controlled here. Optional heavy dependencies (Ollama, ChromaDB,
Whisper, Faker) are auto-detected at runtime; if they are missing, the app
falls back to lightweight, dependency-free implementations so it still runs.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parent.parent          # repo root
PKG = Path(__file__).resolve().parent                  # digisaarthi/
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "digisaarthi.db"
SCHEMA_PATH = PKG / "database" / "schema.sql"
KB_DOC = PKG / "knowledge_base" / "sbi_services.md"
CHROMA_DIR = DATA_DIR / "chroma"

DATA_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- LLM
# If Ollama is running locally, DigiSaarthi uses it for natural-language
# generation. Otherwise it uses a deterministic template engine so the
# demo always works. Pull a model first:  `ollama pull llama3.2`
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")
USE_LLM = os.environ.get("DIGISAARTHI_USE_LLM", "auto")  # "auto" | "on" | "off"

# ---------------------------------------------------------------- languages
SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "हिन्दी (Hindi)",
    "ta": "தமிழ் (Tamil)",
    "te": "తెలుగు (Telugu)",
    "bn": "বাংলা (Bengali)",
}

# Digital services we track adoption for.
DIGITAL_SERVICES = [
    "upi_payment",
    "bill_payment",
    "mobile_recharge",
    "micro_sip",
    "fixed_deposit",
    "micro_insurance",
]

SERVICE_LABELS = {
    "upi_payment": "UPI Payments",
    "bill_payment": "Bill Payments",
    "mobile_recharge": "Mobile Recharge",
    "micro_sip": "Monthly Investment (SIP)",
    "fixed_deposit": "Fixed Deposit",
    "micro_insurance": "Micro Insurance",
}

BRAND = {
    "name": "DigiSaarthi",
    "tagline": "From hesitation to habit.",
    "navy": "#0E2A47",
    "blue": "#1C5D99",
    "amber": "#E8A317",
}
