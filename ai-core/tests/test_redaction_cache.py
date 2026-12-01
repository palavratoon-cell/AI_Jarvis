from nexus_ai.gateway.cache import TTLCache
from nexus_ai.gateway.redaction import redact


def test_redacts_valid_cpf_and_keeps_invalid():
    text, found = redact("CPF 529.982.247-25 e inválido 111.111.111-11")
    assert "[REDACTED:cpf]" in text and "529.982.247-25" not in text
    assert "111.111.111-11" in text
    assert found == ["cpf"]


def test_redacts_email_cnpj_card_and_keys():
    text, found = redact("a@b.com 11.222.333/0001-81 4111 1111 1111 1111 sk-abcdefghijklmnopqrstuv")
    assert set(found) == {"email", "cnpj", "credit_card", "api_key"}
    assert "a@b.com" not in text and "4111" not in text and "sk-abc" not in text


def test_non_luhn_number_is_kept():
    text, found = redact("pedido 1234567890123456")
    assert found == [] and "1234567890123456" in text


def test_redacts_jwt():
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.abcdefghijk123"
    text, found = redact(f"token {jwt}")
    assert found == ["jwt"] and jwt not in text


def test_plain_text_untouched():
    assert redact("Calcule a órbita de transferência de Hohmann.") == ("Calcule a órbita de transferência de Hohmann.", [])


def test_cache_expires_and_evicts_lru():
    now = [0.0]
    cache: TTLCache[str] = TTLCache(10, 2, clock=lambda: now[0])
    cache.put("a", "1"); cache.put("b", "2")
    assert cache.get("a") == "1"
    cache.put("c", "3")  # remove "b" (menos recente)
    assert cache.get("b") is None and cache.get("a") == "1"
    now[0] = 11
    assert cache.get("a") is None


def test_cache_disabled_with_zero_ttl():
    cache: TTLCache[str] = TTLCache(0, 10)
    cache.put("a", "1")
    assert cache.get("a") is None
