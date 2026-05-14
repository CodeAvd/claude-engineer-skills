---
name: qa-test-strategy
description: "Design a test strategy for a QA case. Picks the right depth for the risk (light static review for a no-op cleanup; full multi-level plan for production-affecting changes), then writes a phased plan another agent or human can execute. Triggers: 'write a test strategy', 'plan testing for TASK-XXXX', 'how should we test this', 'test plan for this MR', 'design the QA approach', 'напиши стратегию', 'как тестировать', 'план тестирования'. Use AFTER qa-context-gather. This skill produces the plan; it does not execute or audit it — that's qa-strategy-review and qa-test-review."
---

# QA Test Strategy

Turn a context document into an executable test plan. The plan should be concrete enough that another agent or tester can run it without asking clarifying questions, and calibrated enough that you don't burn an afternoon on a no-op.

## Prerequisite

A context document at `workspace/cases/<CASE-ID>/context.md`, produced by `qa-context-gather`. If it doesn't exist or is missing key fields (affected services, nature of change, environments), run `qa-context-gather` first. A strategy built on a thin context is the most expensive kind of mistake — looks thorough, misses what matters.

## Step 1: Pick the depth, then build the plan

Before listing checks, classify the change. Depth is determined by *blast radius* and *reversibility*, not by ticket size.

| Change type                                  | Typical depth                                  |
| -------------------------------------------- | ---------------------------------------------- |
| CI no-op (rules already filter / dead code)  | Static + CI only                               |
| Refactor with no behavior change             | Static + CI, spot-check Live                   |
| Bugfix in existing logic                     | Static + CI + Live + targeted Negative         |
| New feature with DB migration                | All five levels                                |
| Production-affecting CI / deploy / migration | All five, extra weight on Negative & Regression |

If the answer is "all five levels", say so and move on. If the answer is "static + CI only", say so and move on — and *write down why* the deeper levels were skipped. Skips are a first-class part of the plan; the strategy reviewer will examine them next.

A change is "production-affecting" if any of the following is true:
- it modifies CI/CD that runs on tags or main,
- it adds, removes, or changes the way migrations are applied,
- it changes auth, payments, or anything user-data-shaped,
- it removes infrastructure (e.g., a CI job, a helm chart, a script) that something else depends on.

## Step 2: Levels (use as a menu)

Each level has a clear purpose. Use the ones that actually exercise this change.

### Level 1 — Static analysis

Verify correctness by reading code and config alone. No execution needed.

- Does the diff do what the ticket says, nothing more, nothing less?
- Are YAML/JSON/SQL files syntactically valid?
- Do `include:` / import paths point at things that still exist?
- For multi-repo changes that *should* be identical, compare hashes (don't trust your eyes).
- Are there semantic consequences the diff hides? (e.g., removing the only `migrations:up` job means new migrations silently won't apply.)
- Does the change match its own MR description?

For internal CI changes: compare templates that look identical (`gitlab-ci-deploy.yml` vs `gitlab-ci-deploy-non-migration.yml`); read `rules:` to know when each job actually fires.

### Level 2 — CI/CD verification

Read pipeline state. No deploy yet.

- Lint/test/build on the MR pipeline — green?
- Develop pipeline behaves how today; what would change after merge?
- Which stands actually consume this change? (alpha / bravo / charlie / delta / echo / foxtrot / dev / preprod / prod)
- Recent pipeline history for the service — any pattern of failures?
- For production-affecting changes: tag/release pipeline behavior.

For specific GitLab API calls, use your team's GitLab/GitHub API skill — it should own token, base URL, and the exact command shape. Specify in the strategy *which* pipelines you'll inspect (by ref and project), not the curl commands.

### Level 3 — Live environment testing

Deploy to a stand and verify behavior end-to-end.

- Pick a safe stand for QA (typically foxtrot or delta).
- Document pre-deploy behavior for whatever the change affects, so you have a baseline.
- Trigger the deploy.
- Smoke test: does the service start and respond?
- Functional test: exercise the specific path the change touches.
- Integration check: do the consumers of this service still work?

For talking to internal services, use your team's VPN/bastion skill — it should own SSH, the VPN bridge, and any grpcurl/curl wrappers.

### Level 4 — Negative and destructive testing

Try to break it. The goal isn't to prove it works on the happy path; it's to find the failure modes.

- Missing dependencies — what happens if an expected resource is absent?
- Invalid input on affected endpoints.
- Concurrent requests on newly modified paths.
- Rollback: if this change is reverted, does the system recover?
- Partial deploy: what if only some replicas have the new code?
- Stand differences: same input, different stands, same result?

CI/CD-specific negative scenarios:
- The "day after" — what happens when the *next* migration is added on top of this change?
- Manual pipeline trigger — does it still work?
- Rollback to a previous tag — does the service still start with old code?

### Level 5 — Regression and broader impact

Verify nothing else broke.

- Consumers of this service — still working?
- Shared resources (DBs, queues, config maps) — still healthy?
- Monitoring — any new alert or error spike after deploy?
- Pipeline timings — anything that got 10x slower?

## Output

Write to `workspace/cases/<CASE-ID>/strategy.md`:

```markdown
# Test Strategy: <TICKET-ID>

## Change summary
One paragraph from context.md.

## Risk assessment
- Severity: [low | medium | high | critical]
- Blast radius: [single service | multiple services | all stands | prod-affecting]
- Reversibility: [trivial revert | needs migration | irreversible]

## Depth chosen
[e.g., "Static + CI only — this is a no-op cleanup. Skipping Live/Negative/Regression because there is no runtime behavior to exercise."]

## Level 1 — Static
### Checks
- [Concrete check, not a placeholder]
### Evidence to collect
- [What proves the check passed]

## Level 2 — CI/CD
... (only if not skipped)

## Level 3 — Live
... (only if not skipped)

## Level 4 — Negative
... (only if not skipped)

## Level 5 — Regression
... (only if not skipped)

## Verdict criteria
- PASS if: [specific, measurable]
- BLOCK if: [specific, measurable]
- FAIL if: [specific, measurable]

## Open questions
- [Anything that could change the verdict]
```

Use **PASS / BLOCK / FAIL** consistently across the suite — every other QA skill expects these labels.

### Writing good checks

A good check tells the executor *what to do* and *what to measure*, in one or two sentences. A bad check restates the goal.

Example 1
- Bad: "Verify migrations work."
- Good: "On foxtrot, run `make migrate-up` against the MR build; confirm the new migration appears in `schema_migrations` and that `make migrate-down` rolls it back cleanly."

Example 2
- Bad: "Check that pipeline is green."
- Good: "On the MR pipeline, confirm `lint`, `test`, and `build` succeed; record the pipeline ID. If `migrations:up:prod` is in the develop pipeline but not the MR, note it as a gap."

## Handing off to an execution agent

If the next step is a separate agent that will *run* the strategy, see `references/agent-handoff.md` for what the handoff prompt should include. The strategy doc itself stays focused on what to test and why; the handoff prompt adds the operational details (which skills to call, where to write findings).

## Common strategy gaps

Real-world failures, worth pre-empting in your plan:

- **Only checking develop, ignoring release tags.** CI can behave differently on `vX.Y.Z`; a strategy that only inspects develop pipelines misses production behavior.
- **Bytewise-equal != functionally equal forever.** Two files with the same hash today can diverge tomorrow; the strategy should note this as a future risk if it's relying on the equivalence.
- **Ignoring parallel MRs.** Other open MRs in the same repo can conflict with or duplicate this change. Always check `merge_requests?state=opened` for the project.
- **`allow_failure: true` masking.** A job that's been failing under `allow_failure` won't show as a regression. Removing it can be the right call, but it removes visibility — say so.
- **Trusting MR descriptions over diffs.** "Remove unused CI config" can be removing the active production mechanism. Check the diff, not the prose.
- **Missing the day-after scenario.** What happens when the next change ships *on top of* this one? If this change removes infrastructure, the next change that needs it will silently fail.
