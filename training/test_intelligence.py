import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import intelligence


def test_profiles():
    assert intelligence.detect_model_profile("Mistral-5-Flash.gguf") == "mistral"
    assert intelligence.detect_model_profile("Blockus-Qwen2.5-7B.gguf") == "qwen"
    assert intelligence.detect_model_profile("DeepSeek-R1.gguf") == "deepseek"


def test_task_router():
    assert intelligence.classify_task("corrige mon code Python") == "code"
    assert intelligence.classify_task("calcule cette équation") == "math"
    assert intelligence.classify_task("quelle est la date de sortie ?") == "factual"
    assert intelligence.classify_task("écris une chanson") == "creative"
    assert intelligence.classify_task("Wesh, explique-moi les agents IA") == "general"


def test_router_scores_mixed_prompts():
    assert intelligence.classify_task("calcule cette équation puis vérifie le résultat") == "math"
    assert intelligence.classify_task("corrige le bug dans mon script Python") == "code"
    assert intelligence.classify_task("quelle est la date de sortie et le prix ?") == "factual"


def test_router_handles_accents_and_cpp():
    assert intelligence.classify_task("corrige mon programme C++") == "code"
    assert intelligence.classify_task("quelle est l'actualité récente ?") == "factual"
    assert intelligence.classify_task("résous cette équation") == "math"


def test_beta_gate():
    assert intelligence.enabled(False) is False
    assert intelligence.enabled(True) is True


def test_rule_hides_chain_of_thought():
    rule = intelligence.build_rule("Mistral-5-Flash.gguf", "corrige ce code Python")
    assert "mistral" in rule.lower()
    assert "chaîne de pensée" in rule
    assert "Code Coach" in rule


def test_router_patterns_and_cache():
    intelligence.classify_task.cache_clear()
    intelligence.build_rule.cache_clear()
    assert intelligence.classify_task("corrige ce code Python") == "code"
    assert intelligence.classify_task("calcule 12 + 8") == "math"
    assert intelligence.classify_task("quelle est la date aujourd'hui ?") == "factual"
    assert intelligence.classify_task("écris une chanson") == "creative"
    first = intelligence.build_rule("Blockus-Qwen2.5-7B.gguf", "corrige ce code Python")
    second = intelligence.build_rule("Blockus-Qwen2.5-7B.gguf", "corrige ce code Python")
    assert first == second
    assert intelligence.build_rule.cache_info().hits >= 1


def test_long_input_is_bounded_before_cache():
    intelligence.classify_task.cache_clear()
    marker = " corrige ce code Python"
    first = intelligence.classify_task("x" * 10000 + marker)
    second = intelligence.classify_task("x" * 10000 + marker + " différent")
    assert first == "general"
    assert second == "general"
    assert intelligence.classify_task.cache_info().currsize == 1
