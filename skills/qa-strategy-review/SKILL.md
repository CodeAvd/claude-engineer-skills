---
name: qa-strategy-review
description: "Adversarial audit of a test strategy BEFORE execution. Catches missing checks, unverified assumptions, mismatched depth, and unclear verdict criteria — while it's still cheap to fix. Triggers: 'review this strategy', 'check the test plan before we run it', 'is this strategy complete', 'what am I missing in the plan', 'audit the strategy', 'validate the plan before testing', 'проверь стратегию', 'разнеси план'. Use AFTER qa-test-strategy and BEFORE test execution. Don't confuse with qa-test-review, which audits the results afterwards."
---

# QA Strategy Review

A code review for a test plan. Read the strategy, push on it, find what would waste time or produce false confidence, and decide whether it's ready to execute.

## When to use this

After `qa-test-strategy` has produced `workspace/cases/<CASE-ID>/strategy.md`, before any test runs. Run it whenever the cost of finding a gap mid-execution is higher than the cost of finding it now — which is almost always for non-trivial changes.

If the answer is "this strategy is fine, ship it", say so quickly and move on. The point is to catch real gaps, not to perform thoroughness.

## What you're reviewing for

Two failure modes — both are equally bad:

1. **False confidence.** The plan looks thorough but skips a critical path. Tester runs it, declares PASS, prod breaks anyway.
2. **Wasted effort.** The plan tests things that can't possibly fail given the change. Tester spends a day producing evidence nobody needs.

Most strategies have some of both. Your job is to surface them and recommend the smallest change that fixes both.

## How to read the strategy

### 1. Coverage — does the plan exercise the change?

For each level the strategy uses, ask:

- Does this level actually touch the changed code or config?
- Are there environments affected by the change that the plan doesn't visit? (Develop only, when tags also matter, is a recurring miss.)
- For multi-service changes, does the plan test the boundary between services, or just each side in isolation?
- For changes that interact with parallel MRs, does the plan acknowledge them?

### 2. Assumptions — what is the plan taking on faith?

Find every claim in the strategy that isn't backed by evidence and classify it:

- **Verified** — the strategy cites an artifact (pipeline ID, file hash, API response) that proves it.
- **Plausible** — it's a reasonable inference but no direct evidence is offered. Acceptable if the cost of being wrong is low; flag it if the cost is high.
- **Unverified** — claimed without support. Always flag.

Common assumptions to push on:
- "This file is identical to that file" — was a hash compared, or did the author eyeball it?
- "This job doesn't run for this service" — was it confirmed against a real pipeline, or inferred from `rules:`?
- "No other migration mechanism exists" — was the Dockerfile checked? The helm chart? The Makefile?
- "This is a no-op" — was runtime behavior actually compared before/after?

### 3. Depth — is it proportional to the risk?

Compare the chosen depth to the risk the context document describes.

- High risk (production data, payments, auth, prod CI) → expect all five levels, with weight on Negative and Regression.
- Medium risk (new feature, integration) → expect Levels 1-4.
- Low risk (no-op cleanup, doc change) → Levels 1-2 is fine.

Red flags: critical change tested only at Levels 1-2, or trivial change with five levels of theater. If the strategy explicitly skipped a level, check the skip reason — "no behavior to exercise" is fine, "ran out of time" isn't.

### 4. Negative scenarios — what could go wrong that the plan won't catch?

For every "what should work" check, ask the inverse: what could *quietly* break?

- The deploy succeeds but the feature is silently disabled.
- Only part of the change rolls out (e.g., new code, old config).
- The change ships fine, then the *next* change on top of it breaks because the infrastructure this one removed is gone.
- The rollback path was never tested.
- New data created after the change behaves differently from migrated old data.

If these scenarios aren't in the plan, decide whether they should be.

### 5. Evidence — does the plan say what to collect?

Each check should specify what evidence proves it passed. "Verified that the pipeline ran" is not evidence; "pipeline 35141 — `migrations:up:prod` job status `success`, log shows X applied migrations" is.

If evidence specs are missing, the executor will improvise, and you'll end up arguing about whether something was actually checked.

### 6. Verdict criteria — can a tester unambiguously call PASS / BLOCK / FAIL?

- Is each criterion specific and measurable?
- Is the difference between BLOCK (can't be tested further until something resolves) and FAIL (tested and broken) clear?
- Are there open questions in the strategy that could change the verdict? If so, the strategy isn't ready — those need to be resolved or downgraded to "won't affect verdict".

## Output

Write to `workspace/cases/<CASE-ID>/strategy-review.md`:

```markdown
# Strategy Review: <TICKET-ID>

## Overall assessment
[APPROVED | NEEDS REVISION | BLOCKED]

## Coverage
- Level 1 (Static): adequate / gaps / correctly skipped
- Level 2 (CI/CD): adequate / gaps / correctly skipped
- Level 3 (Live): adequate / gaps / correctly skipped
- Level 4 (Negative): adequate / gaps / correctly skipped
- Level 5 (Regression): adequate / gaps / correctly skipped

## Critical gaps
1. [What's missing, why it matters, what to add]

## Unverified assumptions
1. [Assumption — what evidence would verify it]

## Over-testing (can be removed)
1. [Check that adds no signal — why]

## Recommendations
- [Specific action per gap, in priority order]

## Verdict
[Ready to execute | Fix gaps first | Fundamental rethink needed]
```

Use **APPROVED / NEEDS REVISION / BLOCKED** for the strategy itself; the case-level verdict is **PASS / BLOCK / FAIL** and lives in the strategy and findings docs.

## A few patterns that come up often

- **Develop pipelines only.** Strategy checks only `ref=develop`. Production runs on tags. Add a tag-pipeline check if the change affects CI.
- **Hash comparison stops at "today".** "Files match" is true at this commit; the strategy should note divergence risk if the equivalence is load-bearing.
- **Ignored parallel MRs.** Strategy doesn't acknowledge other open MRs in the same repo that touch overlapping files. Check `merge_requests?state=opened`.
- **`allow_failure` removal framed as cleanup.** Removing a job under `allow_failure: true` looks safe but takes away the only signal. Decide whether the visibility was useful before approving the removal.
- **MR description treated as specification.** Strategy lists checks against the MR description instead of the diff. Always anchor on the diff.
- **No "day after".** Strategy verifies the change ships clean but doesn't ask what happens when the next change builds on top of it.

## Adversarial questions to always ask

These belong in your head while reading the strategy:

- If I were the assignee, would I trust this plan enough to merge based on its results?
- If this ships and breaks production, would the strategy's checks have caught it?
- Is there a scenario a senior engineer would immediately ask about that's missing here?
- Is the strategy testing what's *easy* to test or what's *important* to test?
