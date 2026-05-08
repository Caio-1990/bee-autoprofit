import pytest


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REVENDAMAIS_SCHEDULER_ENABLED", "false")
    from bee_autoprofit.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
