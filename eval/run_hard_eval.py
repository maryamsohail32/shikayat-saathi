"""
run_hard_eval.py - held-out "hard" cases par honest evaluation.

Chalane ka tareeqa (project root se):
    python -m eval.run_hard_eval --label template        # asli graph, template mode
    python -m eval.run_hard_eval --baseline --label kw   # simple keyword baseline
    python -m eval.run_hard_eval --llm --label llm       # asli graph, LLM mode (key chahiye)

Kya report hota hai:
  - in-scope detection: precision / recall / F1 / accuracy
  - category accuracy (jo cases expected in-scope hain, un par; out-of-scope predict karna galat gina jata hai)
  - per-category accuracy + confusion matrix
  - escalation level accuracy (strict: category/scope galat ho to bhi level alag se gina jata hai)
  - threat flag recall (agar adapter threat_flagged deta hai)
  - latency (mean / p95)
  - failures CSV: error analysis ke liye (why_failed column tum khud bharogi)

Honest-eval rules:
  1. Code freeze ke BAAD kisi aur se naye cases likhwao aur is file mein add karo.
  2. 100% aaye to shak karo: cases kitne mushkil hain?
  3. Results JSON mein date + git commit save hota hai, taake numbers ka source saabit ho.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import subprocess
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Callable

HERE = Path(__file__).parent
DEFAULT_CASES = HERE / "hard_cases.jsonl"
RESULTS_DIR = HERE / "results"


# ---------------------------------------------------------------------------
# Simple keyword baseline (sirf script ko test karne aur "kitna behtar" dikhane ke liye)
# ---------------------------------------------------------------------------
_KEYWORDS: dict[str, list[str]] = {
    "electricity": ["bijli", "k-electric", "lesco", "meter reading", "electricity", "الیکٹرک", "بجلی"],
    "gas": ["gas", "ssgc", "sngpl", "chulha", "گیس"],
    "telecom": ["internet", "ptcl", "jazz", "zong", "ufone", "telenor", "nayatel", "signal", "net "],
    "banking": ["bank", "atm", "account", "debit", "credit card", "hbl", "meezan"],
    "ecommerce": ["daraz", "courier", "parcel", "seller", "tcs", "online"],
}
_OUT_KEYWORDS = ["zameen", "qabza", "harass", "blackmail", "fir", "hospital", "doctor", "pti", "pmln"]
_FORMAL = re.compile(r"written complaint|formal complaint|تحریری|likh kar|likh chuke|complaint number", re.I)
_INFORMAL = re.compile(r"helpline|hotline|call|customer care|customer service|bataya|bola|msg|mail|email|dm|branch", re.I)
_UNRESOLVED = re.compile(r"nahi|nahin|no reply|no response|jawab nahi|reply nahi|kuch nahi hua|hal nahi", re.I)


def baseline_predict(text: str) -> dict:
    """Simple keyword baseline, app ke scope (5 categories) aur levels (1/2/3) par."""
    lowered = text.lower()
    if any(kw in lowered for kw in _OUT_KEYWORDS):
        return {"in_scope": False, "category": None, "level": None, "threat_flagged": None}
    scores = {cat: sum(kw in lowered for kw in kws) for cat, kws in _KEYWORDS.items()}
    best, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score == 0:
        return {"in_scope": False, "category": None, "level": None, "threat_flagged": None}
    if _FORMAL.search(text) and _UNRESOLVED.search(text):
        level = 3
    elif _INFORMAL.search(text) and _UNRESOLVED.search(text):
        level = 2
    else:
        level = 1
    return {"in_scope": True, "category": best, "level": level, "threat_flagged": None}


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def load_cases(path: Path) -> list[dict]:
    """JSONL file se cases parhta hai (har line ek JSON object)."""
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0



def _why_failed(case: dict, pred: dict, problems: list) -> str:
    """Failure ki pehli wazahat (tags par mabni); author isay review karke theek kare."""
    tags = set(case.get("tags", []))
    reasons = []
    if "no_obvious_keyword" in tags:
        reasons.append("Text mein category ka wazeh keyword nahi; rules miss kar gaye")
    if "urdu_script" in tags:
        reasons.append("Urdu script text; keyword rules zyada tar Roman Urdu/English par hain")
    if "spelling_variants" in tags:
        reasons.append("Roman Urdu spelling variant keyword list se match nahi hua")
    if "mixed_category" in tags:
        reasons.append("Do categories ke keywords mile; zyada score wali category jeet gayi")
    if "keyword_trap" in tags:
        reasons.append("Keyword trap: category word hai lekin asal case scope se bahar hai")
    if "vague" in tags:
        reasons.append("Bohat vague text; koi category signal nahi")
    if "old_resolved_complaint" in tags:
        reasons.append("Purani hal-shuda complaint ko prior attempt samajh liya gaya")
    if "threat_language" in tags:
        reasons.append("Threat language par safety router ne refer-out kiya")
    if "level" in problems and not reasons:
        reasons.append("Prior attempt / unresolved signal rules se detect nahi hua")
    if "category" in problems and not reasons:
        reasons.append("Category keywords ka score asal category se zyada kisi aur ka aya")
    if "scope" in problems and not reasons:
        reasons.append("Scope signal (in/out) rules se ghalat parha gaya")
    return "; ".join(reasons) or "Manual review chahiye"


def evaluate(cases: list[dict], predict: Callable[[str], dict]) -> dict:
    """Har case par predict chalata hai aur metrics nikalta hai.
    cases: load_cases ka output. predict: text -> dict (adapter.predict ya baseline_predict).
    """
    rows: list[dict] = []
    latencies: list[float] = []
    for case in cases:
        started = time.perf_counter()
        try:
            prediction = predict(case["text"])
            error = None
        except Exception as exc:  # crash bhi ek failure hai, chhupana nahi
            prediction, error = {"in_scope": None, "category": None, "level": None}, repr(exc)
        latencies.append(time.perf_counter() - started)
        rows.append({"case": case, "pred": prediction, "error": error})

    # ---- scope metrics
    tp = sum(r["case"]["in_scope"] and r["pred"].get("in_scope") is True for r in rows)
    fn = sum(r["case"]["in_scope"] and r["pred"].get("in_scope") is not True for r in rows)
    fp = sum((not r["case"]["in_scope"]) and r["pred"].get("in_scope") is True for r in rows)
    tn = sum((not r["case"]["in_scope"]) and r["pred"].get("in_scope") is not True for r in rows)
    precision, recall = _safe_div(tp, tp + fp), _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)

    # ---- category + level (sirf expected in-scope cases)
    in_scope_rows = [r for r in rows if r["case"]["in_scope"]]
    cat_ok = [r["pred"].get("category") == r["case"]["category"] for r in in_scope_rows]
    level_ok = [r["pred"].get("level") == r["case"]["level"] for r in in_scope_rows]

    per_cat: dict[str, list[bool]] = defaultdict(list)
    confusion: dict[str, Counter] = defaultdict(Counter)
    for r in in_scope_rows:
        expected = r["case"]["category"]
        predicted = r["pred"].get("category") if r["pred"].get("in_scope") else "out_of_scope"
        per_cat[expected].append(predicted == expected)
        confusion[expected][predicted or "none"] += 1

    # ---- threat flag (optional)
    threat_cases = [r for r in rows if r["case"].get("threat")]
    threat_known = [r for r in threat_cases if r["pred"].get("threat_flagged") is not None]
    threat_recall = (
        _safe_div(sum(bool(r["pred"]["threat_flagged"]) for r in threat_known), len(threat_known))
        if threat_known
        else None
    )

    # ---- failures (error analysis)
    failures: list[dict] = []
    for r in rows:
        case, pred = r["case"], r["pred"]
        problems = []
        if bool(pred.get("in_scope")) != case["in_scope"]:
            problems.append("scope")
        if case["in_scope"] and pred.get("category") != case["category"]:
            problems.append("category")
        if case["in_scope"] and pred.get("level") != case["level"]:
            problems.append("level")
        if r["error"]:
            problems.append("crash")
        if problems:
            failures.append(
                {
                    "id": case["id"],
                    "problems": "+".join(problems),
                    "text": case["text"],
                    "tags": ",".join(case.get("tags", [])),
                    "expected": f"scope={case['in_scope']} cat={case['category']} level={case['level']}",
                    "predicted": f"scope={pred.get('in_scope')} cat={pred.get('category')} level={pred.get('level')}",
                    "error": r["error"] or "",
                    "why_failed": _why_failed(case, pred, problems),
                }
            )

    ordered = sorted(latencies)
    p95 = ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))] if ordered else 0.0
    return {
        "n_cases": len(rows),
        "scope": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall, "f1": f1,
                  "accuracy": _safe_div(tp + tn, len(rows))},
        "category_accuracy": _safe_div(sum(cat_ok), len(cat_ok)),
        "level_accuracy": _safe_div(sum(level_ok), len(level_ok)),
        "per_category": {k: {"correct": sum(v), "total": len(v)} for k, v in sorted(per_cat.items())},
        "confusion": {k: dict(v) for k, v in sorted(confusion.items())},
        "threat_recall": threat_recall,
        "latency_mean_s": statistics.mean(latencies) if latencies else 0.0,
        "latency_p95_s": p95,
        "failures": failures,
    }


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return "unknown"


def print_report(report: dict, label: str) -> None:
    s = report["scope"]
    print(f"\n=== Hard eval [{label}] | {report['n_cases']} cases ===")
    print(f"Scope    : precision {s['precision']:.2f}  recall {s['recall']:.2f}  F1 {s['f1']:.2f}  accuracy {s['accuracy']:.2f}  (tp {s['tp']} fp {s['fp']} fn {s['fn']} tn {s['tn']})")
    print(f"Category : {report['category_accuracy']:.1%} (expected in-scope cases par)")
    print(f"Level    : {report['level_accuracy']:.1%}")
    if report["threat_recall"] is not None:
        print(f"Threat   : recall {report['threat_recall']:.0%}")
    print(f"Latency  : mean {report['latency_mean_s']:.2f}s  p95 {report['latency_p95_s']:.2f}s")
    print("Per category:", ", ".join(f"{k} {v['correct']}/{v['total']}" for k, v in report["per_category"].items()))
    print("Confusion (expected -> predicted):")
    for expected, row in report["confusion"].items():
        print(f"  {expected:12s} {row}")
    print(f"Failures : {len(report['failures'])} (CSV mein why_failed column bharo)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Shikayat Saathi hard evaluation")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES, help="JSONL cases ka path")
    parser.add_argument("--label", default="run", help="results file ka naam (jaise llm / template / kw)")
    parser.add_argument("--baseline", action="store_true", help="graph ki jagah keyword baseline chalao")
    parser.add_argument("--llm", action="store_true", help="LLM mode (GROQ_API_KEY chahiye)")
    parser.add_argument("--save-last", action="store_true",
                        help="eval/results/last_hard_eval.json bhi likho (UI dashboard ke liye)")
    args = parser.parse_args()

    if args.baseline:
        predict = baseline_predict
    else:
        from eval.adapter import predict as _predict  # noqa: WPS433 (late import)

        def predict(text: str) -> dict:
            return _predict(text, use_llm=args.llm)

    cases = load_cases(args.cases)
    report = evaluate(cases, predict)
    print_report(report, args.label)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = RESULTS_DIR / f"hard_{args.label}_{stamp}"
    meta = {"label": args.label, "timestamp": stamp, "git_commit": _git_commit(), "cases_file": str(args.cases.name)}
    base.with_suffix(".json").write_text(
        json.dumps({**meta, **{k: v for k, v in report.items() if k != "failures"}}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    if report["failures"]:
        with base.with_name(base.name + "_failures.csv").open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(report["failures"][0].keys()))
            writer.writeheader()
            writer.writerows(report["failures"])
    print(f"Saved: {base.with_suffix('.json').name}")
    if args.save_last:
        last = RESULTS_DIR / "last_hard_eval.json"
        last.write_text(
            json.dumps({**meta, **report}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Saved: {last.name}")


if __name__ == "__main__":
    main()
