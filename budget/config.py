"""Model settings, read from outside the code.

Locally they come from .env. On Streamlit Community Cloud they come from the
app's Secrets, which Streamlit also exposes as environment variables.
"""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class ModelSettings:
    base_url: str
    api_key: str = field(repr=False)
    models: tuple[str, ...]


def load_model_settings() -> ModelSettings:
    load_dotenv()
    names = os.getenv("LLM_MODELS", "").split(",")
    return ModelSettings(
        base_url=os.getenv("LLM_BASE_URL", "").strip(),
        api_key=os.getenv("LLM_API_KEY", "").strip(),
        models=tuple(name.strip() for name in names if name.strip()),
    )
