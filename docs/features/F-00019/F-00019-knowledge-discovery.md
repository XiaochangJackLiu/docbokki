---
schema: 3
uid: F-00019
type: feature
slug: knowledge-discovery
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/21
evidence:
- stage: delivery
  commit: 0192aab0bd0fa5d2bd4dda55b5fde5af86dbcf113342dad62650040b23dc9685
  path: src/docbokki/discovery.py
- stage: acceptance
  commit: 25c6b2b2a196882192833971e8c1ff61b9f18f10f00a29c469fef437569a867c
  path: tests/run.sh
  command: sh tests/run.sh
- stage: acceptance
  commit: 0192aab0bd0fa5d2bd4dda55b5fde5af86dbcf113342dad62650040b23dc9685
  path: tests/native_ci.py
  command: uv run --locked python tests/native_ci.py darwin
- stage: acceptance
  commit: 0192aab0bd0fa5d2bd4dda55b5fde5af86dbcf113342dad62650040b23dc9685
  path: tests/guides.py
  command: uv run --locked python tests/guides.py
- stage: acceptance
  commit: 0192aab0bd0fa5d2bd4dda55b5fde5af86dbcf113342dad62650040b23dc9685
  path: tests/discovery.py
  command: uv run --locked python tests/discovery.py
- stage: acceptance
  commit: 90117867a8bccd2465845bde88277a41d91863b682d7ac2fbc06c2c234677aaf
  path: tests/native_ci.py
  command: uv run --locked python tests/native_ci.py darwin
- stage: acceptance
  commit: 88a23e6a645f819705b6e367124c5cf270ed431780e7b17d0c19c69249c104c3
  path: tests/handoff.py
  command: uv run --locked python tests/handoff.py
- stage: acceptance
  commit: 90117867a8bccd2465845bde88277a41d91863b682d7ac2fbc06c2c234677aaf
  path: tests/run.sh
  command: sh tests/run.sh origin/main
---

# Find a procedure and trace it to its Features

A maintainer knows the word “TestPyPI” but has no release link or chat history. From a fresh checkout, they can find the release runbook at `docs/features/F-00013/release-runbook.md`, identify the Features it explains and find their way back from a Feature. An agent can reproduce the answer and cite its sources.

The [product vision](../../vision.md) sets this outcome for 0.6.0. The [record and view decision](../../decisions/D-00002-records-and-views.md "D-00002") separates maintained procedures from the results of a query.

## Acceptance criteria

1. Search for `TestPyPI` in a clean checkout of this project. Return the existing runbook with a usable path, line and excerpt. Find a formal record by ID and by title. Explain an empty result without treating it as a broken register.
2. Follow the runbook to [release automation](../F-00013/F-00013-release-automation.md "F-00013") and the [version handoff](../F-00014/F-00014-version-bump-cd.md "F-00014"). From either Feature, show the incoming runbook reference with its source location. Distinguish an ordinary citation from an explicit relationship. Text matches alone never create links.
3. In a separate opted-in project, create a Guide with prerequisites, procedure and verification. Review a committed revision, find the Guide from a documented Feature, revise it with fresh review and retire it. Each operation leaves the Feature, its approval and its Milestone counts intact.
4. Compare terminal and JSON results across two clean clones, including tied matches, duplicate links and non-ASCII text. Make local edits and verify the reported source and change indicator. Invalid records must produce a diagnostic before any partial results.
5. Prove that reads leave tracked files and the Git index unchanged. Exclude untracked notes, generated indexes and paths outside the register. Preserve IDs, paths, receipts and ordinary Markdown on opt-in. Exercise the installed wheel and source distribution, including a project with no Guides.
6. Demonstrate the same lookup in the README and agent skill. Include compatibility, upgrade and verification steps in the release notes.

## Boundaries

Keep results local and reproducible. Leave semantic ranking, agent context assembly, change impact analysis and visualization for later. No automatic conversion of existing runbooks, package release or publication workflow changes are in scope.

## Designs

- [Search and backlinks in a single checkout](../../design/DS-00005-discovery-queries.md "DS-00005")
- [Guide lifecycle and register opt-in](../../design/DS-00006-guide-lifecycle.md "DS-00006")

## Verification notes

### Delivery 1

The development CLI searches formal records and tracked Markdown, reports direct backlinks with source lines and distinguishes citations from relationships in the bundled ontology. Guide review and retirement require explicit register v5 opt-in. The README and skill demonstrate discovery on the existing v3 register.

### Acceptance 2

The macOS regression suite passed for the initial implementation, including search, backlinks, Guide review, upgrade rollback, modified ontology bounds, real Git hooks and historical approvals. Later checks below cover the Guide namespace refinement.

### Acceptance 3

The installed wheel and source distribution both passed on macOS. Each restored the same Guide state and citation results in a fresh clone. Plan order, Task prerequisites and ownership resolved to the correct source lines.

### Acceptance 4

The v2, v3 and v4 upgrade checks passed. An ordinary Guide-like title stayed readable before opt-in and blocked an ambiguous upgrade. After upgrade, v5 reserved Guide IDs before the first allocation. Reopening required a fresh review. Retirement preserved the accepted Feature bytes and Milestone count.

### Acceptance 5

Search ordering, Unicode, private-file exclusion, symlink ancestors, changed inputs, staged conflicts and citation grouping passed. In two additional clean clones of this repository, search found TestPyPI at release-runbook.md line 72. Backlinks for both release Features cited lines 3 and 63. Looking up the runbook found both release notes and the product vision. Terminal and JSON output agreed across clones and register files and Git index bytes were unchanged.

### Acceptance 6

After the independent review, both installed distributions passed on macOS, including Guide review and backlink queries. The release archive matched the checkout byte for byte after aligning the coverage settings with the build format. In two clean project clones, both renderers agreed on all four lookups and left the index and register unchanged.

### Acceptance 7

Restoring the previous active Plan together with its matching index after a committed reopening failed validation in both the worktree and staged tree. The fresh review and handoff passed. This additional regression covers the same review history check as Guides.

### Acceptance 8

The full macOS regression suite passed with 27 unit tests. It covered 387 of 391 changed executable Python lines (98.98%). The unit-only sample covered 68.54% and was rejected by the 90% gate. Regression tests reproduce stale Guide receipts, collisions in existing directories, cross-field Markdown references and incorrect source lines. Upgrade rollback passed on v2, v3 and v4.
