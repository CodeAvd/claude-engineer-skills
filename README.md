# claude-engineer-skills

> Open-source library of Claude Agent Skills with reproducible evaluations: coding principles, QA workflows, and writing-quality patterns.

A skill is a folder with a `SKILL.md` file: a system prompt plus structured guidance Claude loads when its trigger fires. Unlike one-off prompts buried in a chat, skills are version-controlled, testable, and shareable across projects.

This repo collects seven skills I use day-to-day, scrubbed of organisation-specific references, and includes a reproducible eval harness for the QA workflow skill so you can measure whether the skill actually moves the needle vs. a plain "you are a QA engineer" baseline.

Read more on the design idea in Anthropic's [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/news/skills) blog post.

## Install

As a Claude Code / Claude Agent SDK plugin:

```bash
git clone https://github.com/CodeAvd/claude-engineer-skills.git
# point your client's skill loader at ./skills (mechanism depends on your client)
```

Or copy individual skills:

```bash
cp -r claude-engineer-skills/skills/karpathy-principles ~/.claude/skills/
```

## Skills

| Skill                | When it fires                                                       | Eval        |
| -------------------- | ------------------------------------------------------------------- | ----------- |
| `karpathy-principles`| Apply think / simplify / surgical / verify lens to any task         | —           |
| `humanizer`          | Strip 29 AI-writing patterns from text; optional voice calibration  | —           |
| `qa-context-gather`  | Assemble Jira + MR + Slack + repo context before designing tests    | —           |
| `qa-test-strategy`   | Turn a context doc into a depth-calibrated, executable test plan    | ✅ harness |
| `qa-strategy-review` | Adversarial audit of a test plan *before* execution                 | —           |
| `qa-test-review`     | Adversarial audit of test *results* before posting findings         | —           |
| `qa-justification`   | Convert findings into audience-appropriate Jira / Slack write-ups   | —           |

The QA chain is meant to be used in order: `qa-context-gather` → `qa-test-strategy` → `qa-strategy-review` → (execute) → `qa-test-review` → `qa-justification`.

## Eval: qa-test-strategy

A reproducible harness compares the skill against a baseline ("you are a QA engineer, design a test strategy") on 10 fixture cases — 3 easy (no-op cleanups, doc updates), 4 medium (new endpoints, validation rules, dependency bumps), and 3 hard (concurrency, multi-service migrations, auth refresh).

Each generated strategy is scored by an LLM judge on four 0-5 axes:

- **signal_coverage** — addresses the expected signals for that case
- **risk_calibration** — depth matches difficulty (no overkill on easy, no under-test on hard)
- **evidence_first** — names concrete commands / pipelines / endpoints / queries
- **noise_vs_signal** — concise, no motivational filler

### Reproduce

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...

# baseline
python -m evals.qa_test_strategy.run_eval --baseline > results-baseline.json

# with skill
python -m evals.qa_test_strategy.run_eval --with-skill > results-skill.json

# compare
python -m evals.qa_test_strategy.run_eval --compare results-baseline.json results-skill.json
```

Approximate cost on Claude Sonnet 4.5: \$3–8 per full run (30 model calls — 10 baseline gens + 10 skill gens + 10 judge calls).

### Results

| Run         | Overall avg | Easy avg | Medium avg | Hard avg |
| ----------- | ----------- | -------- | ---------- | -------- |
| Baseline    | _pending_   | _pending_| _pending_  | _pending_|
| With skill  | _pending_   | _pending_| _pending_  | _pending_|
| **Delta**   | _pending_   | _pending_| _pending_  | _pending_|

Numbers will be filled in once the harness has been run against the upstream API. Re-run locally to verify the claim for yourself — the harness is the contract, not the table.

### Structural tests

The eval set, harness imports, and skill-content invariants are checked by `pytest` without needing an API key:

```bash
pytest tests/ -v
```

## Skill structure

Each skill is a folder containing one `SKILL.md` file:

```
skills/<skill-name>/SKILL.md
```

`SKILL.md` is YAML frontmatter (name, description, optional metadata) followed by Markdown body. The description is what your client matches against to decide when to load the skill — keep it specific, list trigger phrases, and call out the prerequisite or follow-up skill if it sits in a chain.

```markdown
---
name: qa-test-strategy
description: |
  Design a test strategy for a QA case. Picks the right depth for the risk...
  Triggers: 'write a test strategy', 'plan testing for TASK-XXXX', ...
  Use AFTER qa-context-gather.
---

# Skill body — Markdown, becomes the system prompt
...
```

## Contributing

PRs welcome — especially for:

- additional eval cases (hard cases with concrete `expected_signals` are most useful)
- new skills with a similar discipline (frontmatter + reproducible eval where it makes sense)
- judge-rubric refinements

Keep skills generic — no organisation-specific tooling, ticket prefixes, or internal hostnames.

## License

MIT. See `LICENSE`.
