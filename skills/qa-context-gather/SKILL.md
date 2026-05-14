---
name: qa-context-gather
description: "First step of a QA workflow: assemble what the tester needs to know about a change before designing tests. Pulls from Jira, GitLab MRs and pipelines, Slack, repo config (CI templates, Dockerfile, helm values), and prior cases in workspace/. Triggers: 'gather context for TASK-XXXX', 'pull all info for this ticket', 'what does this MR actually change', 'what do I need to know before testing', 'context for QA', 'research this task before testing', 'собери контекст', 'что в этом тикете', 'разбери MR'. Use this BEFORE qa-test-strategy. Don't skip it for unfamiliar tickets — most QA failures are missing context, not bad tests."
---

# QA Context Gather

The first step of a QA case. Assemble what a tester needs to know about a change before designing any test plan. Outputs a single context document that the next skill (`qa-test-strategy`) consumes.

## Why this exists

Most "missed bug" stories trace back to context the tester didn't have: a side effect in another service, a feature flag, a parallel MR, a behavior that only differs on prod tags. By the time the bug ships, the missing context was usually findable — nobody looked. This skill makes the look-up systematic and produces a written record of what was checked (and what wasn't).

## How this skill fits in

This is step 1 of the case loop:

1. **`qa-context-gather`** ← you are here
2. `qa-test-strategy` (consumes the context document)
3. `qa-strategy-review` (audits the strategy before execution)
4. *(test execution)*
5. `qa-test-review` (audits the results)
6. `qa-justification` (writes the stakeholder communication)

The output of this skill is a markdown file at `workspace/cases/<CASE-ID>/context.md`. Create the case directory if it doesn't exist.

## What to gather

This is a triage, not a checklist. For each source, decide quickly whether it's likely to carry signal for *this* change, then go deep on the ones that do. A one-line CI cleanup ticket doesn't need a Slack search; a payment-flow refactor probably does.

### Jira ticket

The minimum: summary, description, acceptance criteria, comments, linked issues. Look for:
- the gap between what the ticket says it should do and what the diff actually does,
- edge cases mentioned in comments but not in the description,
- sub-tasks or linked tickets that touch the same code,
- design docs or specs in the description.

### GitLab MR(s)

For each MR linked to the ticket, fetch via your platform-specific GitLab/GitHub API skill (don't paste raw curl — those skills handle tokens, base URL, and platform quirks). What you actually want from the MR:

- the diff, with attention to: which files, what kind of change (feature / refactor / config / CI / migration), and whether anything got renamed or deleted,
- pipeline status on the MR (which jobs ran, which were filtered out by `rules:`),
- the diff between the MR branch and develop (sometimes that's not what the MR description claims),
- comments on the MR, especially from reviewers who already pushed back.

For non-trivial changes, also pull:
- recent develop pipelines for the same project, to know what "normal" looks like,
- other open MRs in the same repo (parallel work conflicts hide here),
- the latest release tag pipeline, so you know what's actually in production.

### CI/CD configuration

For changes that touch CI, deployments, or anything that runs in a pipeline:
- `.gitlab-ci.yml` in the repo, plus the templates it includes (mostly under `infrastructure/ci-components`, project ID 13),
- which jobs run for develop vs. tag vs. MR — the `rules:` blocks tell you,
- migration and seed jobs, and whether they're gated by `allow_failure` (silent breakage hides here),
- deploy job target stand and helm values used.

### Service architecture

For functional changes:
- `Dockerfile` / `build/Dockerfile` — what actually ends up in the image,
- `Makefile` for available commands,
- `deployments/helm/values-local.yaml` and any stand-specific overrides,
- proto files if it's a gRPC service (proto changes ripple to consumers),
- direct dependencies in `go.mod` / `package.json`.

### Slack and team context

Search for the ticket ID and the affected service name. What you're looking for:
- prior incidents involving the same service,
- threads where the assignee or another engineer flagged a concern,
- deployment announcements that hint at coordination needed.

If the ticket has been quiet on Slack, that's also signal — note it.

### Project memory and prior cases

Check `workspace/cases/` for past testing of this service or related tickets. Often a similar change was tested two months ago and the gotcha is documented there. Also look at `workspace/knowledge/promoted/` for canonical knowledge about the service.

## Cross-referencing

After gathering, actively look for *contradictions* between sources — that's where bugs hide:

- Does the MR diff match what the ticket description claims?
- Does the CI config actually do what the comments claim it does? (Comments lie; rules don't.)
- Are there files in the repo that the Dockerfile doesn't copy? (Dead code, or a deployment bug?)
- Do pipeline jobs that "should" run actually run? Verify with the pipeline jobs API, not by reading YAML.
- Are there other open MRs that touch the same files?

Note every discrepancy in the output document, even if you can't resolve it yet. The strategy skill will use these as targets.

## Output

Write to `workspace/cases/<CASE-ID>/context.md`:

```markdown
# QA Context: <TICKET-ID>

## Summary
One paragraph: what this change does, in plain language. Include the affected service(s) and the kind of change.

## Changes
- Service(s) affected:
- Files modified:
- Nature of change: [feature | bugfix | refactor | config | ci | migration]
- Reversibility: [trivial revert | needs migration to roll back | irreversible]

## Pipeline & CI
- MR pipeline: <ID>, status, jobs that ran
- Develop pipeline: how this change would behave on develop
- Tag/release pipeline: how this would behave on a vX.Y.Z tag (only if the change affects CI or deploy)
- Jobs filtered out by rules:
- Migration mechanism (if relevant):

## Dependencies & Side Effects
- Services that call this one:
- Shared databases, queues, configs:
- Feature flags involved:

## Environment Details
- Stands currently running this code:
- Endpoints to reach the service (grpcurl host:port, HTTP URL):
- Relevant env vars or values overrides:

## Discrepancies and Open Questions
- [Discrepancy 1] — what conflicts, between which sources
- [Open question] — what couldn't be determined, what would resolve it
```

## Common patterns to watch for

These come up often enough to call out explicitly:

- **Migration-only changes.** If the MR touches `.gitlab-ci-migrations.yml` or files under `migrations/`, verify the migration mechanism still exists in the target service after the change. Removing `migrations:up` is a recurring footgun.
- **Deploy template switches.** `gitlab-ci-deploy.yml` vs `gitlab-ci-deploy-non-migration.yml` — check whether they actually differ for this service before assuming the swap is a no-op.
- **Proto changes.** If `.proto` files change, list every consumer service that imports them; those need to be tested too.
- **Stand-specific behavior.** Some services behave differently on alpha vs prod — different env vars, feature flags, or helm values. The change might be a no-op on dev and live on prod.
- **`allow_failure: true` masking.** A job that's been silently failing for weeks won't show as a regression. Removing the job is often equivalent to deleting the only signal you had — note this and decide whether the visibility was useful.
- **Tag pipelines vs develop pipelines.** CI behavior often diverges. A change that's safe on every push to develop can still break on the next release tag.

## When to stop gathering

Stop when you can answer these without guessing:

- What does this change actually do in production?
- Which environments and services are affected?
- What could go wrong, even if you don't yet know how to test for it?
- What evidence do you have for each of those answers?

If you can't, list the gap explicitly in the "Open Questions" section. The strategy skill is responsible for designing checks that close those gaps; *this* skill's job is to surface them.
