import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
KNOWLEDGE_BASE_DIR = ROOT_DIR / "knowledge_base"

# Load environment
load_dotenv(ROOT_DIR / ".env", override=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "auto")

# Available production-grade & future-ready models
AVAILABLE_MODELS = {
    "⚡ Auto (AI-Selected Best Model)": "auto",
    "OpenAI GPT-4o Mini (Fast & Cost Effective)": "gpt-4o-mini",
    "OpenAI GPT-4o (High Reasoning & Multi-Modal)": "gpt-4o",
    "OpenAI GPT-5 / Next-Gen Frontier (Auto-Adaptive)": "gpt-5",
    "OpenAI o1 (Deep Deliberative Reasoning)": "o1",
    "Anthropic Claude 3.5 Sonnet (Industry #1 Coding & Security)": "claude-3-5-sonnet-20241022",
    "Anthropic Claude 3.7 Sonnet (Hybrid Reasoning)": "claude-3-7-sonnet-20250219"
}

def get_openai_client():
    if not OPENAI_API_KEY or OPENAI_API_KEY.startswith("your_"):
        return None
    from openai import OpenAI
    return OpenAI(api_key=OPENAI_API_KEY)

def get_anthropic_client():
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY.startswith("your_"):
        return None
    from anthropic import Anthropic
    return Anthropic(api_key=ANTHROPIC_API_KEY)
