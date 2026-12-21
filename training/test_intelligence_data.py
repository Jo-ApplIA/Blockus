from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_sft import check_no_leakage, validate


def test_committed_intelligence_data_has_a_real_holdout():
    train_rows = validate(ROOT / "data" / "intelligence_sft_v2.jsonl")
    eval_rows = validate(ROOT / "data" / "intelligence_eval_v2.jsonl")
    assert len(train_rows) >= 60
    assert len(eval_rows) >= 8
    assert check_no_leakage(train_rows, eval_rows)
