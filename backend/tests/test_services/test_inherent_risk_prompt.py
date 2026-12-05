from app.config.settings import get_settings
from app.services.inherent_risk import _system_prompt


def test_system_prompt_uses_configured_industry(monkeypatch):
    monkeypatch.setenv("ORG_INDUSTRY", "e-commerce")
    get_settings.cache_clear()
    try:
        assert "e-commerce" in _system_prompt()
        assert "{industry_label}" not in _system_prompt()
    finally:
        monkeypatch.delenv("ORG_INDUSTRY")
        get_settings.cache_clear()


def test_system_prompt_defaults_to_enterprise():
    get_settings.cache_clear()
    assert "Enterprise Fraud Risk SME" in _system_prompt()
