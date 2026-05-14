---
name: qa-justification
description: "Turn QA findings into clear, audience-appropriate communication: detailed internal documentation plus the concise Jira comment or Slack message that actually gets read. Includes the audit trail for why something was or wasn't tested. Triggers: 'write up the QA results', 'draft a Jira comment', 'summarize for the team', 'justify the testing', 'post the findings', 'обоснуй', 'напиши комментарий в Jira', 'напиши в слак', 'что писать в тикет'. Use after qa-test-review has cleared the findings; produces the artifact that closes the case."
---

# QA Justification

The last step of a case. Take the reviewed findings and produce the writing that goes back to humans — the assignee on Jira, a colleague in DM, the team channel. Different audiences need different shapes; this skill picks the right shape and writes it.

## Why this matters

Findings on their own are data. People can't act on data without context: what does it mean for the merge decision, what risk remains, what should happen next. The write-up is where the testing actually pays for itself. Done well, it builds trust — the reader can see the reasoning was thoughtful, the gaps were acknowledged, and the verdict is justified. Done badly, it sounds like CYA and gets ignored.

## Inputs

This skill consumes:

- `workspace/cases/<CASE-ID>/context.md`
- `workspace/cases/<CASE-ID>/strategy.md`
- `workspace/cases/<CASE-ID>/findings.md`
- `workspace/cases/<CASE-ID>/test-review.md`

If `test-review.md` says findings need a re-run, stop and surface that — don't write the comment yet.

## Language

Match the language of the original ticket / channel / DM unless the user explicitly asks otherwise. Russian Jira ticket → Russian comment. Mixed-language thread → match the most recent message. When in doubt, English. Don't translate proper nouns, error messages, or pipeline IDs — those stay verbatim.

## Audience calibration

Different audiences need different formats:

| Audience                  | Format                | Length        | Focus                                  |
| ------------------------- | --------------------- | ------------- | -------------------------------------- |
| Jira comment (assignee)   | Bullet-tight          | 5–15 lines    | Verdict + blockers + concrete next step |
| Slack DM (one colleague)  | Conversational        | 3–5 sentences | Summary + the one thing they need to do |
| Team channel              | Structured update     | 10–20 lines   | Context + findings + decisions          |
| Internal QA doc           | Full detail           | Unlimited     | Evidence + reasoning + gaps             |
| Incident / escalation     | Timeline + impact     | As needed     | What broke + blast radius + fix path    |

## Verdict labels

Use **PASS / BLOCK / FAIL** consistently — the same labels appear in `strategy.md` and `test-review.md`. Don't invent new ones for the write-up.

- **PASS** — change is safe to merge with the residual risk noted.
- **BLOCK** — testing can't conclude until something resolves (missing access, pre-existing bug, ambiguous spec).
- **FAIL** — change is broken or unsafe in a reproducible way; needs work before re-test.

## Internal documentation (full detail)

Write to `workspace/cases/<CASE-ID>/justification.md`:

```markdown
# QA Justification: <TICKET-ID>

## What was tested
[Specific description of the change and the scope of testing]

## Why this approach
[Reasoning behind the depth chosen — why these levels, why these checks]

## Key findings
1. [Finding with evidence reference: pipeline ID, file hash, log line]

## What was NOT tested and why
- [Skipped check] — [reason: no-op | no access | low risk | time constraint]

## Risk remaining
[Honest assessment of what could still go wrong, with rough likelihood]

## Verdict
PASS / BLOCK / FAIL — one sentence summary

## Recommended actions
- [Specific next step per stakeholder]
```

This is the audit trail. Anyone questioning the testing in three months should be able to read this and reconstruct what was done and why.

## Jira comment (concise)

Write to `workspace/cases/<CASE-ID>/jira-comment.md`. Principles:

- Lead with the verdict — assignees skim.
- State facts, not process. "migrations:up runs on prod" beats "I checked the pipeline and discovered that…".
- Keep under 15 lines. If something's unclear, they'll ask.
- Include the specific evidence inline (pipeline IDs, file paths, hashes). Don't paste full URLs unless they add information.
- End with one concrete ask.
- Use Jira mentions: `[~accountid:XXX]`.

Pattern:

```
[~accountid:XXX]

<component-1>, <component-2> — PASS. <One-sentence why>.

<component-3> — BLOCK. <Key evidence>. <Risk if merged anyway>.

Proposal: <concrete next step>.

Side note: <anything non-blocking but worth knowing>.
```

## Slack message (brief)

Write to `workspace/cases/<CASE-ID>/slack-message.md`. Principles:

- One message, not a wall of text.
- Lead with what ticket: "По TASK-XXXX —" or "Re: TASK-XXXX —".
- State what's OK and what's not in one breath.
- End with the ask or a pointer to Jira for details.
- Match the recipient's preferred language.

Pattern (RU):

```
Привет! По TASK-XXXX — <что ок, что нет>. <Ключевой факт>. Предлагаю <действие>. Детали в Jira.
```

Pattern (EN):

```
Hey — TASK-XXXX: <what's fine, what isn't>. <Key fact>. Proposing <action>. Detail in Jira.
```

## Writing principles

### Be direct

- Bad: "After conducting a thorough analysis of the merge request pipelines and comparing the develop branch state…"
- Good: "migrations:up runs on all environments including prod (pipeline 35141). Removing it breaks production migrations."

### Be specific

- Bad: "There might be issues with the deployment process."
- Good: "Removing `.gitlab-ci-migrations.yml` removes the only mechanism applying SQL migrations. New files in `migrations/` will silently not apply."

### Acknowledge uncertainty

- Bad: "Everything is fine."
- Good: "3 MRs are PASS (no-op). game-statistics is BLOCK — no alternative migration mechanism found. Couldn't verify helm chart (no access to `infrastructure/helm`)."

### Separate facts from recommendations

- Fact: "Pipeline 35141 (v0.4.1) runs `migrations:up:prod` successfully."
- Recommendation: "Merge the 3 safe MRs; split game-statistics into a separate ticket."

A reader should be able to disagree with the recommendation while still trusting the facts.

## Evidence references

When a claim matters, point at evidence the reader can re-verify:

- **Pipeline IDs** — "pipeline 35141"
- **API artifacts** — "`projects/46/pipelines/35141/jobs`"
- **File locations** — "`build/Dockerfile` line 14"
- **Commit SHAs** — for pinpointing when something changed
- **File hashes** — when claiming two files are identical
- **Timestamps** — when the recency of evidence matters

Never write "I checked and it's fine" without saying *what* you checked. The reader needs a path to verify the claim themselves.

## Handling pushback

When someone pushes back on the QA, the response style matters more than the words.

- **"Why didn't you test X?"** — Either it was deliberately skipped (state the reason from the strategy) or it's a gap (acknowledge and offer to add it). Don't defend a gap as a feature.
- **"This seems excessive."** — Explain the risk that justified the depth. If they're right that it was over-tested, agree and trim next time.
- **"How can you be sure?"** — Point at specific evidence. If certainty is limited, say so. "I'm sure about A and B; for C the evidence is indirect — would need to re-run on stand X to be certain."
- **"We need to ship now."** — Separate "safe to ship" from "fully tested". State the residual risk specifically and let the decision-maker decide.

The goal isn't to win the conversation; it's to give the reader what they need to decide well.

## A worked example

A real-world case, condensed:

- Context: 4 MRs across 4 services, all "remove unused CI config". Same diff in each repo.
- Strategy: Static + CI verification. Skip Live (no runtime change claimed).
- Findings: 3 MRs are no-op. 4th (game-statistics) removes `.gitlab-ci-migrations.yml`, which is the only place the migration runs.
- Test review: Findings approved; verdict consistent with strategy criteria.

Jira comment:

```
[~accountid:XXX]

TASK-1234 — 3 MRs are PASS, 1 is BLOCK.

PASS: <repo-1>, <repo-2>, <repo-3>. Diff is byte-equal removal of unused includes; pipelines 35138 / 35139 / 35140 unchanged from develop.

BLOCK: <repo-4>. Removing `.gitlab-ci-migrations.yml` removes the only `migrations:up:prod` job (last seen in pipeline 35141, v0.4.1). No alternative migration mechanism in the Dockerfile or helm chart.

Proposal: merge 3 safe MRs now, split <repo-4> into its own ticket with a replacement migration mechanism.
```

That's the model. Lead with verdict, evidence inline, one concrete ask.
