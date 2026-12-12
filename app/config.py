import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    search_results_per_query: int = int(os.getenv("SEARCH_RESULTS_PER_QUERY", "5"))
    max_revision_cycles: int = int(os.getenv("MAX_REVISION_CYCLES", "2"))
