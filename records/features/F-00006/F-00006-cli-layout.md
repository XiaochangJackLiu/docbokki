---
schema: 3
uid: F-00006
type: feature
slug: cli-layout
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/1
evidence:
- stage: delivery
  commit: a05935790a92be5257b8bd73a774d0be3f37d5dec33656d8a13b813ad4355eb1
  path: pyproject.toml
- stage: acceptance
  commit: a05935790a92be5257b8bd73a774d0be3f37d5dec33656d8a13b813ad4355eb1
  path: tests/run.sh
  command: sh tests/run.sh
---

# Build the CLI at the repository root

Move the Python project to the root and keep the skill as instructions and references. Keep migration snapshots accessible in immutable ancestors. Verify the clean build, identical wheel, existing receipts and full regression suite.

## Verification notes

### Delivery 1

The Python package builds from the root and the skill holds instructions and references.

### Acceptance 2

Linux regression tests, staged hooks and archived evidence checks passed. The rebuilt wheel matches the previously verified artifact byte for byte.
