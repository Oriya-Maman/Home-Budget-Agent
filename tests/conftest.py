import pytest

from budget import saved


@pytest.fixture(autouse=True)
def approved_file(tmp_path, monkeypatch):
    """Tests never touch what the user really approved."""
    file = tmp_path / "saved" / "approved.json"
    monkeypatch.setattr(saved, "FILE", file)
    return file


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    """Tests never use the real key, even when there is a .env file."""
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODELS"):
        monkeypatch.setenv(name, "")
