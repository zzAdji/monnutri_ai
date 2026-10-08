import pytest

from monnutri.vision.eval_scan import choose_confidence_threshold, percentile, summarize


def row(truth, pred, top3=None, diff="standard", f1t="", f1p="", conf="0.9", lat="2000", mt="", mp="", err=""):
    return {"photo_id": "p", "dish_id_truth": truth, "difficulty": diff, "dish_id_pred_top1": pred,
            "dish_id_pred_top3": top3 or pred, "mass_truth_g": mt, "mass_pred_g": mp, "f1_truth": f1t,
            "f1_pred": f1p, "confidence": conf, "latency_ms": lat, "cost": "0.01", "error_flag": err}


def test_percentile():
    assert percentile([1, 2, 3, 4, 5], 0.5) == 3
    assert percentile([], 0.5) is None
    assert percentile([10, 20], 0.95) == pytest.approx(19.5)


def test_summary_metrics():
    rows = [
        row("a", "a"), row("a", "b", top3="b|a|c"), row("b", "b", diff="hard"), row("c", "a", diff="hard"),
        row("a", "a", f1t="red", f1p="green", mt="500", mp="600"),
        row("__none__", "unknown"), row("__unknown__", "a"),
        row("a", "a", err="timeout"),
    ]
    s = summarize(rows)
    assert s["n_in_scope"] == 5 and s["n_out_of_scope"] == 2
    assert s["top1"] == pytest.approx(3 / 5)
    assert s["top3"] == pytest.approx(4 / 5)
    assert s["severe_errors"] == 1
    assert s["oos_flagged_rate"] == pytest.approx(0.5)
    assert s["mass_mape"] == pytest.approx(0.2) and s["mass_bias"] > 0
    assert s["top1_by_difficulty"]["hard"] == pytest.approx(0.5)
    assert s["failure_rate"] == pytest.approx(1 / 8)


def test_confidence_threshold_selection():
    rows = [row("a", "a", conf="0.95")] * 9 + [row("a", "b", conf="0.40")] * 3 + [row("a", "a", conf="0.60")] * 2
    thr = choose_confidence_threshold(rows, target_precision=0.95)
    assert thr is not None and thr > 0.40
