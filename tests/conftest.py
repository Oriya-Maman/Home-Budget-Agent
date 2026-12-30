import pytest

from budget import saved


@pytest.fixture(autouse=True)
def approved_file(tmp_path, monkeypatch):
    """Tests never touch what the user really approved."""
    file = tmp_path / "saved" / "approved.json"
    monkeypatch.setattr(saved, "FILE", file)
    return file
