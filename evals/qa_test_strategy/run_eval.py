"""
Reproducible eval for the qa-test-strategy skill.

Compares two runs side-by-side:
  baseline    — plain "You are a QA engineer" system prompt
  with-skill  — the qa-test-strategy SKILL.md loaded as system prompt

Each run is judged by an LLM rubric on 4 criteria (0-5 each):
  signal_coverage      — how many expected_signals the strategy covers
  risk_calibration     — depth matches the case difficulty (no overkill, no under-test)
  evidence_first       — names concrete commands/endpoints/queries, not vague checks
  noise_vs_signal      — concise, non-redundant, no fluff

Usage:
  export ANTHROPIC_API_KEY=sk-ant-...
  python -m evals.qa_test_strategy.run_eval --baseline > results-baseline.json
  python -m evals.qa_test_strategy.run_eval --with-skill > results-skill.json
  python -m evals.qa_test_strategy.run_eval --compare results-baseline.json results-skill.json
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from pathlib import Path

try:
    from anthropic import Anthropic
except ImportError:
    print("Install: pip install anthropic", file=sys.stderr)
    raise

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
EVAL_SET = HERE / "eval_set.json"
SKILL_PATH = REPO / "skills" / "qa-test-strategy" / "SKILL.md"

MODEL = "claude-sonnet-4-5-20250929"  # override via --model if needed
JUDGE_MODEL = "claude-sonnet-4-5-20250929"
MAX_TOKENS = 2000

BASELINE_SYSTEM = (
    "You are a QA engineer. When given a change description, design a test strategy: "
    "what to check, in what order, and how to know it passed."
)

JUDGE_RUBRIC = """\
You are scoring a QA test strategy on 4 criteria. Each 0-5.

CRITERIA:

1. signal_coverage (0-5)
   How many of these expected signals did the strategy actually address?
   Expected signals: {signals}
   - 0: addressed none
   - 3: addressed about half, surface-level
   - 5: addressed all/most, with substance

2. risk_calibration (0-5)
   Does the depth match the difficulty of the change?
   Difficulty: {difficulty}
   - easy + light strategy = 5
   - easy + heavy strategy = 2 (overkill)
   - hard + light strategy = 1 (under-test)
   - hard + heavy strategy = 5

3. evidence_first (0-5)
   Does it name concrete commands / pipelines / endpoints / queries to run,
   rather than vague "verify behavior" / "check it works"?
   - 0: pure abstractions
   - 5: every check has a concrete artifact (command, URL, metric name, log query)

4. noise_vs_signal (0-5)
   Concise, no redundancy, no motivational filler?
   - 0: bloated, repetitive, generic platitudes
   - 5: every sentence carries information

INPUT CASE:
{case_input}

STRATEGY UNDER REVIEW:
{strategy}

Return strict JSON only, no prose:
{{"signal_coverage": N, "risk_calibration": N, "evidence_first": N, "noise_vs_signal": N, "notes": "one-line reason"}}
"""


def load_skill_prompt() -> str:
    """Strip frontmatter, return SKILL.md body as system prompt."""
    text = SKILL_PATH.read_text()
    if text.startswith("---"):
        # drop frontmatter block
        _, _, rest = text.partition("\n---\n")
        return rest.strip()
    return text.strip()


def generate_strategy(client: Anthropic, system: str, user_input: str, model: str) -> str:
    msg = client.messages.create(
        model=model,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user_input}],
    )
    return msg.content[0].text


def judge(client: Anthropic, case: dict, strategy: str, model: str) -> dict:
    prompt = JUDGE_RUBRIC.format(
        signals=", ".join(case["expected_signals"]),
        difficulty=case["difficulty"],
        case_input=case["input"],
        strategy=strategy,
    )
    msg = client.messages.create(
        model=model,
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    # tolerate possible code-fence wrapping
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)


def score_avg(scores: dict) -> float:
    keys = ("signal_coverage", "risk_calibration", "evidence_first", "noise_vs_signal")
    return statistics.mean(scores[k] for k in keys)


def run_eval(eval_path: Path, with_skill: bool, n: int | None = None, model: str = MODEL) -> list[dict]:
    """
    Run eval over cases. Returns list of {case_id, scores, avg, strategy}.
    n: optionally limit to first N cases (for smoke tests).
    """
    cases = json.loads(eval_path.read_text())
    if n is not None:
        cases = cases[:n]
    client = Anthropic()
    system = load_skill_prompt() if with_skill else BASELINE_SYSTEM
    results = []
    for case in cases:
        strategy = generate_strategy(client, system, case["input"], model)
        scores = judge(client, case, strategy, JUDGE_MODEL)
        avg = score_avg(scores)
        results.append({
            "case_id": case["id"],
            "difficulty": case["difficulty"],
            "scores": scores,
            "avg": round(avg, 2),
            "strategy": strategy,
        })
    return results


def summarize(results: list[dict]) -> dict:
    by_diff = {}
    for r in results:
        by_diff.setdefault(r["difficulty"], []).append(r["avg"])
    return {
        "overall_avg": round(statistics.mean(r["avg"] for r in results), 2),
        "by_difficulty": {k: round(statistics.mean(v), 2) for k, v in by_diff.items()},
        "n_cases": len(results),
    }


def cmd_compare(baseline_path: Path, skill_path: Path) -> None:
    baseline = json.loads(baseline_path.read_text())
    skill = json.loads(skill_path.read_text())
    b_summary = summarize(baseline["results"])
    s_summary = summarize(skill["results"])
    print(f"baseline  : {b_summary}")
    print(f"with-skill: {s_summary}")
    print(f"delta avg : {s_summary['overall_avg'] - b_summary['overall_avg']:+.2f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--baseline", action="store_true")
    g.add_argument("--with-skill", action="store_true")
    g.add_argument("--compare", nargs=2, metavar=("BASELINE_JSON", "SKILL_JSON"))
    ap.add_argument("--n", type=int, default=None, help="limit to first N cases")
    ap.add_argument("--model", default=MODEL)
    args = ap.parse_args()

    if args.compare:
        cmd_compare(Path(args.compare[0]), Path(args.compare[1]))
        return 0

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: set ANTHROPIC_API_KEY", file=sys.stderr)
        return 2

    results = run_eval(EVAL_SET, with_skill=args.with_skill, n=args.n, model=args.model)
    payload = {
        "mode": "with-skill" if args.with_skill else "baseline",
        "model": args.model,
        "summary": summarize(results),
        "results": results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
