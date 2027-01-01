---
schema: 3
uid: F-00019
type: feature
slug: knowledge-discovery
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/21
evidence: []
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
