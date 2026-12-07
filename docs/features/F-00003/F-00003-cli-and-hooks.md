---
schema: 3
uid: F-00003
type: feature
slug: cli-and-hooks
state: accepted
approval:
  commit: 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150
  blob: 4cb6e171ba3b83754587ddb22f21a37cc01e40bbb224626ca5ab267c960a308f
pull_requests: []
evidence:
- stage: delivery
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/4d4ecfc7d0bddf7281de15888e5df1aa98824ffb/.agents/skills/docbokki/pyproject.toml.snapshot
- stage: acceptance
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  path: history/evidence/4bb32f7ad9aac4bfb8fb0d612662893ab2d33f65/tests/hooks.py.snapshot
  command: sh tests/run.sh
---

# Package the CLI and check staged changes

Run the same CLI version from the skill, a development checkout and an isolated tool installation.

Before a local commit, check the staged Python formatting and lint results and validate the proposed register. A failed check must leave the index and working documents intact.

## Verification notes

### Delivery 1

The package defines one console entry point. The skill, editable checkout and wheel invoke the same implementation. The repository hook installer selects the tracked hooks for this clone.

### Acceptance 2

Codex verified all 18 groups in a fresh full clone. Real commits rejected staged format, lint, link, conflict-marker and reviewed-content failures. A valid index committed despite invalid unstaged content. A local wheel ran with uvx in an empty Git repository.
