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

def test_beta_gate():
    assert intelligence.enabled(False) is False
    assert intelligence.enabled(True) is True

def test_rule_hides_chain_of_thought():
    rule = intelligence.build_rule("Mistral-5-Flash.gguf", "corrige ce code Python")
    assert "mistral" in rule.lower()
    assert "chaîne de pensée" in rule
    assert "Code Coach" in rule
