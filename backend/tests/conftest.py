import pytest


@pytest.fixture(autouse=True)
def clear_settings_cache() -> None:
    from bee_autoprofit.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
