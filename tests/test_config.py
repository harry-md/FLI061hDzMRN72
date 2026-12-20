import pytest

from src import config


@pytest.fixture
def sources(monkeypatch):
    runtime, local = {}, {}
    monkeypatch.setattr(config, "sources", (runtime, local))
    return runtime, local


def test_local_key(sources):
    _, local = sources
    local["GEMINI_API_KEY"] = "local"
    assert config.get_api_key() == "local"


def test_container_override(sources):
    runtime, local = sources
    local["GEMINI_API_KEY"] = "local"
    runtime["API_KEY"] = "runtime"
    assert config.get_api_key() == "runtime"


def test_missing_key(sources):
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        config.get_api_key()


def test_store_name(sources):
    runtime, local = sources
    with pytest.raises(ValueError, match="FILE_SEARCH_STORE_NAME"):
        config.get_store_name()
    local["FILE_SEARCH_STORE_NAME"] = "local"
    runtime["FILE_SEARCH_STORE_NAME"] = "runtime"
    assert config.get_store_name() == "runtime"
