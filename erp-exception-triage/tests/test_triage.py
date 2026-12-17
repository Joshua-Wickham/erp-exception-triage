import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from triage import classify, load_rules, pareto, triage  # noqa: E402

RULES = load_rules()


def test_known_errors_are_classified():
    assert classify("Lot number L1234 not found for item MAT-1", RULES)["rule_id"] == "LOT_NOT_FOUND"
    assert classify("Insufficient on-hand quantity for item X", RULES)["priority"] == "High"
    assert classify("Inventory period OCT-26 is closed", RULES)["area"] == "Accounting"
    assert classify("Locator B-02-1 is disabled for transactions", RULES)["rule_id"] == "LOCATOR_DISABLED"


def test_unknown_error_is_flagged_for_review():
    r = classify("Completion quantity exceeds remaining job quantity", RULES)
    assert r["rule_id"] == "UNCLASSIFIED" and r["priority"] == "Review"


def test_triage_sorts_by_priority_and_measures_time_open():
    df = pd.DataFrame([
        {"error_id": "E1", "created_at": "2026-12-07 08:00", "resolved_at": "2026-12-07 09:30",
         "transaction_type": "Label Print", "item_number": "MAT-1", "error_message": "Barcode scan returned invalid format"},
        {"error_id": "E2", "created_at": "2026-12-07 09:00", "resolved_at": None,
         "transaction_type": "Pick", "item_number": "MAT-2", "error_message": "Insufficient on-hand quantity for item MAT-2"},
    ])
    out = triage(df, RULES)
    assert list(out["error_id"]) == ["E2", "E1"]          # High before Low
    assert out.loc[out.error_id == "E1", "hours_open"].iloc[0] == 1.5


def test_pareto_cumulative_reaches_100():
    df = pd.DataFrame({"category": ["A", "A", "B", "C"]})
    p = pareto(df)
    assert p.iloc[0]["category"] == "A" and p.iloc[-1]["cumulative_pct"] == 100.0
