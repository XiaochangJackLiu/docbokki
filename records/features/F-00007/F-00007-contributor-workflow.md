---
schema: 3
uid: F-00007
type: feature
slug: contributor-workflow
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/2
evidence:
- stage: delivery
  commit: eb64e814cd07886192f1f63ef57b33a7c2a2446128c2c76ca1b883915ce9de29
  path: CONTRIBUTING.md
- stage: acceptance
  commit: eb64e814cd07886192f1f63ef57b33a7c2a2446128c2c76ca1b883915ce9de29
  path: tests/ids.sh
  command: sh tests/ids.sh
---

# Document the contributor workflow

Describe when to branch, CLI allocation of IDs, the planning commit and Draft PR, scoped commit messages and collision recovery. Verify commands against the CLI and keep consumer workflows independent.

## Verification notes

### Delivery 1

Added the proposed contributor workflow.

### Acceptance 2

Concurrent allocation, independent clone collision detection and draft-only repair passed. The contributor policy applies to this repository.
