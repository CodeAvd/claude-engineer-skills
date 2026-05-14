"""
Structural tests for the qa-test-strategy eval harness.

These run WITHOUT an Anthropic API key — they verify the eval set is well-formed,
the skill prompt loads, and the harness module imports cleanly. The actual model
calls are exercised end-to-end in CI manually via `make eval-smoke`.
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EVAL_SET = REPO / "evals" / "qa_test_strategy" / "eval_set.json"
SKILL = REPO / "skills" / "qa-test-strategy" / "SKILL.md"


def test_eval_set_is_valid_json():
    data = json.loads(EVAL_SET.read_text())
    assert isinstance(data, list)
    assert len(data) == 10, f"expected 10 cases, got {len(data)}"


def test_each_case_has_required_fields():
    cases = json.loads(EVAL_SET.read_text())
    required = {"id", "difficulty", "input", "expected_signals"}
    for c in cases:
        missing = required - set(c.keys())
        assert not missing, f"case {c.get('id')} missing {missing}"
        assert c["difficulty"] in {"easy", "medium", "hard"}
        assert isinstance(c["expected_signals"], list)
        assert len(c["expected_signals"]) >= 3


def test_difficulty_distribution_matches_design():
    cases = json.loads(EVAL_SET.read_text())
    counts = {"easy": 0, "medium": 0, "hard": 0}
    for c in cases:
        counts[c["difficulty"]] += 1
    assert counts == {"easy": 3, "medium": 4, "hard": 3}, counts


def test_case_ids_unique():
    cases = json.loads(EVAL_SET.read_text())
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids))


def test_skill_md_exists_and_has_frontmatter():
    text = SKILL.read_text()
    assert text.startswith("---")
    assert "name: qa-test-strategy" in text
    assert "description:" in text


def test_skill_md_clean_of_org_specific_refs():
    text = SKILL.read_text().lower()
    forbidden = ["fanzino", "openclaw", "gitlab.infra", "wg-corp"]
    for word in forbidden:
        assert word not in text, f"skill leaks internal ref: {word}"


def test_run_eval_module_imports():
    # importable without API key
    import importlib
    mod = importlib.import_module("evals.qa_test_strategy.run_eval")
    # functions exist
    assert hasattr(mod, "run_eval")
    assert hasattr(mod, "summarize")
    assert hasattr(mod, "load_skill_prompt")


def test_load_skill_prompt_strips_frontmatter():
    import importlib
    mod = importlib.import_module("evals.qa_test_strategy.run_eval")
    prompt = mod.load_skill_prompt()
    assert not prompt.startswith("---")
    # SKILL.md body starts with the h1 title
    assert prompt.startswith("# QA Test Strategy") or "test strategy" in prompt.lower()
