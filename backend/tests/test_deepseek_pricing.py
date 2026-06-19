import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import LLMConfig


def test_deepseek_chat_pricing_is_nonzero():
    """DeepSeek usage is already tracked; default pricing must produce a
    non-zero cost so the dashboard cost tiles are meaningful."""
    cfg = LLMConfig()
    cost = cfg.estimate_cost("deepseek-chat", prompt_tokens=1000, completion_tokens=1000)
    assert cost > 0


def test_deepseek_reasoner_pricing_is_nonzero():
    cfg = LLMConfig()
    cost = cfg.estimate_cost("deepseek-reasoner", prompt_tokens=1000, completion_tokens=1000)
    assert cost > 0


def test_unknown_model_still_returns_zero():
    cfg = LLMConfig()
    assert cfg.estimate_cost("totally-unknown", 1000, 1000) == 0.0


def test_deepseek_v4_flash_pricing_is_nonzero():
    """env.yaml llm_prod uses deepseek-v4-flash; without a pricing entry every
    call is logged with estimated_cost=0 and the dashboard shows no cost."""
    cfg = LLMConfig()
    cost = cfg.estimate_cost("deepseek-v4-flash", prompt_tokens=1000, completion_tokens=1000)
    assert cost > 0


def test_deepseek_v4_pro_pricing_is_nonzero():
    cfg = LLMConfig()
    cost = cfg.estimate_cost("deepseek-v4-pro", prompt_tokens=1000, completion_tokens=1000)
    assert cost > 0


def test_versioned_model_id_falls_back_to_base_entry():
    """Providers return dated ids (e.g. deepseek-v4-flash-20260115); these must
    price like their base model instead of silently costing zero."""
    cfg = LLMConfig()
    base = cfg.estimate_cost("deepseek-v4-flash", 1000, 1000)
    dated = cfg.estimate_cost("deepseek-v4-flash-20260115", 1000, 1000)
    assert dated == base > 0


def test_exact_match_wins_over_prefix():
    """deepseek-reasoner must not be priced by a shorter prefix entry."""
    cfg = LLMConfig()
    cost = cfg.estimate_cost("deepseek-reasoner", 1000, 1000)
    p = cfg.pricing["deepseek-reasoner"]
    assert cost == p.prompt_price_per_1k + p.completion_price_per_1k
