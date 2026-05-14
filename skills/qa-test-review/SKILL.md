---
name: qa-test-review
description: "Adversarial audit of completed test results AFTER execution: did the tester actually run the strategy, is the evidence sound, are the verdicts justified, what gaps remain? Use as the gate between test execution and posting findings to Jira. Triggers: 'review the test results', 'check the QA findings', 'verify the testing was complete', 'audit the results', 'did we miss anything', 'validate findings before posting', 'перепроверь результаты', 'проверь что натестили'. Don't confuse with qa-strategy-review, which audits the plan BEFORE execution."
---

# QA Test Review

Verify a completed test run before its findings go anywhere a stakeholder will read them. Compare what was supposed to happen to what actually happened, push on the evidence, and decide whether the conclusions hold.

## When to use this

After the executor (agent or human) has produced `workspace/cases/<CASE-ID>/findings.md`, before that document gets summarized into a Jira comment or Slack message via `qa-justification`. If the findings don't survive this review, the write-up shouldn't go out.

## How tests fail silently

These are the patterns to watch for:

- **Right check, wrong reading.** The tester ran what the strategy asked but misinterpreted the output (e.g., declared a feature working because the service responded — but the response was an error envelope).
- **Verdict outpaces evidence.** "PASS" with no evidence of positive behavior, only absence of failure. Absence of failure isn't proof of correctness.
- **Strategy checks dropped.** Listed in `strategy.md` but missing from `findings.md`, with no skip rationale.
- **Stale evidence.** Pipeline IDs from days ago, when the relevant code shipped this morning.
- **Severity miscalibration.** A real production-breaker filed as a minor note, or a cosmetic issue called a blocker.

## Review process

### Step 1 — Map strategy to findings

For each check in `strategy.md`, find the matching entry in `findings.md`. Build the mapping in your head (or in a scratch table) and flag:

- **Missing**: in strategy, not in findings, no explanation.
- **Skipped without justification**: in findings as "skipped" but no reason.
- **Phantom**: in findings, not in strategy. Not always wrong — the executor may have followed the trail somewhere useful — but worth noting and adopting for future runs if so.

### Step 2 — Interrogate the evidence

For each finding, walk the evidence chain:

- **Real?** Could you re-run the check yourself and get the same result? If not, the evidence isn't reproducible, which means it's not really evidence.
- **Supports the claim?** A green pipeline means lint/test/build passed; it does not mean "the feature works". A successful deploy means the binary started; it does not mean the new code path runs.
- **Current?** Pipeline from a week ago doesn't reflect a code change merged yesterday.
- **Complete?** If the change affects multiple stands or services, evidence from one of them isn't evidence for the others.

For the API checks, use your platform API skill to re-run pipeline / job / file lookups. The QA review skill doesn't need to know the curl command — just specify *which* artifact to re-fetch and what status or value would confirm or refute the claim.

### Step 3 — Test the verdicts

For each per-check verdict in findings:

- **PASS.** Is there *positive* evidence the change does what it should, or only an absence of failure? "It deployed and the smoke test responded 200" can be PASS for a deploy check; for a feature check, you want evidence the feature actually fired.
- **BLOCK.** Is the blocker still real and current? Sometimes a blocker resolves while testing is in progress (e.g., a broken dependency gets fixed) and the verdict is now stale.
- **FAIL.** Is the failure reproducible, and is it caused by *this* change? Pre-existing failures masquerading as regressions waste everyone's time.

Then test the overall case verdict against the per-check verdicts and the verdict criteria from `strategy.md`. They should be consistent. If the strategy says "BLOCK if the migration mechanism is missing" and the migration mechanism is missing in findings, the overall verdict has to be BLOCK — even if every other check passed.

### Step 4 — Look for gaps the tester didn't notice

After mapping and verification, scan for things outside the strategy that the run should have caught:

- **Untested environments.** Did the strategy implicitly assume a stand was representative when it wasn't?
- **Untested time horizons.** Will the system still work when the next change ships on top of this one?
- **Untested interactions.** Were dependent services verified, or just the changed service?
- **Severity mistakes.** Anything underrated (real prod-affecting issue → "note") or overrated (cosmetic → "blocker")?

### Step 5 — Decide what happens next

Three outcomes:

- **Findings approved as-is** — proceed to `qa-justification` for the stakeholder write-up.
- **Re-run required** — specific checks need to be redone. List them and why.
- **Escalate** — the findings imply something bigger than this ticket. Flag it.

## Output

Write to `workspace/cases/<CASE-ID>/test-review.md`:

```markdown
# Test Results Review: <TICKET-ID>

## Completeness
- Strategy checks executed: X / Y
- Skipped with justification: N
- Missing without justification: M

## Evidence quality
- Independently verifiable: X / Y
- Stale (>24h): N findings
- Insufficient: M findings

## Verdict assessment
| Check / component | Tester verdict | Reviewer verdict | Agrees? |
|---|---|---|---|
| ... | PASS | PASS | yes — re-verified pipeline 35141 |
| ... | BLOCK | BLOCK | yes — migration mechanism absent in build/Dockerfile |
| ... | PASS | BLOCK | no — only absence of failure, no positive evidence |

## Gaps found
1. [Gap — impact on confidence]

## Re-verification results
- [Any check re-run, what it returned]

## Recommendations
- [Approved as-is | Re-run specific checks | Escalate]

## Final confidence
[HIGH | MEDIUM | LOW] — one sentence why
```

Continue using **PASS / BLOCK / FAIL** for case-level verdicts (matching the strategy and findings docs).

## When to escalate, not just note

Escalate when:

- The tester's verdict contradicts the evidence they collected.
- A production-affecting change comes out at LOW confidence.
- Critical strategy checks were dropped without explanation.
- The evidence suggests a pre-existing problem with no clear owner.

Escalation goes through `qa-justification` (audience: team lead or assignee, with the contradiction stated plainly).

## Adversarial questions to always ask

- If this gets posted to Jira and the change ships, would the assignee feel confident clicking Merge?
- If it ships and breaks prod, would the findings have predicted the failure?
- Did the tester test what's *easy* to test, or what's *important* to test?
- Is there a check that "passed" only because it can't fail given how it was run?
